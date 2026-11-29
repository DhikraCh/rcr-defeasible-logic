import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from core import storage
from core.extensions import compute_extensions, format_trace
from core.grounding import world_is_consistent
from core.reasoner import ReasonerError
from core.theory import Theory, TheoryError, show

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"
MONO = ("Consolas", 10)
MONO_BOLD = ("Consolas", 10, "bold")


def _make_text(parent):
    """Zone de texte en lecture seule avec barre de défilement."""
    frame = ttk.Frame(parent)
    text = tk.Text(frame, wrap="word", font=MONO, state="disabled", padx=6, pady=6)
    scroll = ttk.Scrollbar(frame, command=text.yview)
    text.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    text.pack(side="left", fill="both", expand=True)
    text.tag_configure("title", font=MONO_BOLD)
    text.tag_configure("step", foreground="#0b5cad", font=MONO_BOLD)
    text.tag_configure("blocked", foreground="#b00020")
    text.tag_configure("ok", foreground="#1b7f3b", font=MONO_BOLD)
    return frame, text


def _line_tag(line):
    s = line.strip()
    if s.startswith("Construction de"):
        return "title"
    if s.startswith("Étape"):
        return "step"
    if "bloqué" in s or "non dérivable" in s:
        return "blocked"
    if s.startswith("Vérification finale"):
        return "ok"
    return None


def _set_text(widget, content, color_lines=False):
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    for line in content.split("\n"):
        tag = _line_tag(line) if color_lines else None
        widget.insert("end", line + "\n", (tag,) if tag else ())
    widget.configure(state="disabled")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Logique des défauts – RCR")
        self.geometry("1100x800")
        self.minsize(950, 680)

        # --- style (patch 1)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"),
                        foreground="white", background="#0b5cad", padding=6)
        style.map("Accent.TButton", background=[("active", "#094a8c")])

        self.theory = Theory()
        self.result = None          
        self.path = None            

        self.status = tk.StringVar(value="Prêt.")
        ttk.Label(self, textvariable=self.status, relief="sunken",
                  anchor="w", padding=4).pack(side="bottom", fill="x")
        self._build_toolbar()
        self._build_panels()
        self._build_actions()
        self._build_results()
        self.refresh_lists()

    # construction
    def _build_toolbar(self):
        bar = ttk.Frame(self, padding=6)
        bar.pack(fill="x")
        ttk.Button(bar, text="Nouveau", command=self.new_theory).pack(side="left")
        ttk.Button(bar, text="Ouvrir", command=self.open_file).pack(side="left", padx=4)
        ttk.Button(bar, text="Enregistrer", command=self.save_file).pack(side="left")
        ttk.Button(bar, text="Importer .txt",
                   command=self.import_text).pack(side="left", padx=4)
        ttk.Button(bar, text="Exporter résultats",
                   command=self.export_results).pack(side="left", padx=4)
        mb = ttk.Menubutton(bar, text="Exemples ▾")
        menu = tk.Menu(mb, tearoff=False)
        mb["menu"] = menu
        files = sorted(EXAMPLES_DIR.glob("*.json")) if EXAMPLES_DIR.is_dir() else []
        if not files:
            menu.add_command(label="(aucun exemple trouvé)", state="disabled")
        for p in files:
            menu.add_command(label=p.stem.replace("_", " "),
                             command=lambda p=p: self.load_example(p))
        mb.pack(side="left")

    def _build_panels(self):
        panels = ttk.Frame(self, padding=(6, 0))
        panels.pack(fill="x")
        panels.columnconfigure(0, weight=1)
        panels.columnconfigure(1, weight=1)

        # --- Monde W
        w = ttk.LabelFrame(panels, text="MONDE W", padding=8)
        w.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        w.columnconfigure(1, weight=1)
        ttk.Label(w, text="Formule :").grid(row=0, column=0, sticky="w")
        self.fact_var = tk.StringVar()
        e = ttk.Entry(w, textvariable=self.fact_var, font=MONO)
        e.grid(row=0, column=1, sticky="ew", padx=4)
        e.bind("<Return>", lambda _: self.add_fact())
        b = ttk.Frame(w)
        b.grid(row=1, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Button(b, text="Ajouter formule", command=self.add_fact).pack(side="left")
        ttk.Button(b, text="Supprimer", command=self.remove_fact).pack(side="left", padx=4)
        self.world_list = tk.Listbox(w, height=7, font=MONO, exportselection=False)
        self.world_list.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.world_list.bind("<Double-Button-1>", lambda _: self.edit_fact())
        ttk.Button(w, text="Vérifier la cohérence de W",
                   command=self.check_world).grid(row=3, column=0, columnspan=2,
                                                  sticky="w", pady=(4, 0))

        # --- Défauts D
        d = ttk.LabelFrame(panels, text="DÉFAUTS D", padding=8)
        d.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        d.columnconfigure(1, weight=1)
        self.pre_var, self.just_var, self.cons_var = (tk.StringVar() for _ in range(3))
        for row, (label, var) in enumerate([("Prérequis :", self.pre_var),
                                            ("Justifications :", self.just_var),
                                            ("Conséquent :", self.cons_var)]):
            ttk.Label(d, text=label).grid(row=row, column=0, sticky="w")
            ent = ttk.Entry(d, textvariable=var, font=MONO)
            ent.grid(row=row, column=1, sticky="ew", padx=4, pady=1)
            ent.bind("<Return>", lambda _: self.add_default())
        ttk.Label(d, text="(prérequis vide autorisé ; justifications séparées "
                          "par des virgules ; variables : x, y, z)",
                  foreground="#666").grid(row=3, column=0, columnspan=2, sticky="w")
        b = ttk.Frame(d)
        b.grid(row=4, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Button(b, text="Ajouter défaut", command=self.add_default).pack(side="left")
        ttk.Button(b, text="Supprimer", command=self.remove_default).pack(side="left", padx=4)
        self.defaults_list = tk.Listbox(d, height=5, font=MONO, exportselection=False)
        self.defaults_list.grid(row=5, column=0, columnspan=2, sticky="ew")
        self.defaults_list.bind("<Double-Button-1>", lambda _: self.edit_default())

    def _build_actions(self):
        bar = ttk.Frame(self, padding=6)
        bar.pack(fill="x")
        ttk.Button(bar, text="Générer les extensions", style="Accent.TButton",
                   command=self.generate).pack(side="left")
        ttk.Label(bar, text="   φ :").pack(side="left")
        self.phi_var = tk.StringVar()
        ttk.Entry(bar, textvariable=self.phi_var, font=MONO,
                  width=32).pack(side="left", padx=4)
        ttk.Button(bar, text="Sceptique ?",
                   command=lambda: self.query("sceptique")).pack(side="left")
        ttk.Button(bar, text="Crédule ?",
                   command=lambda: self.query("crédule")).pack(side="left", padx=4)

    def _build_results(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        f1, self.ext_text = _make_text(self.notebook)
        f2, self.trace_text = _make_text(self.notebook)
        f3, self.query_text = _make_text(self.notebook)
        self.notebook.add(f1, text="Extensions")
        self.notebook.add(f2, text="Trace de construction")
        self.notebook.add(f3, text="Requête")

    # helpers
    def refresh_lists(self):
        self.world_list.delete(0, "end")
        for i, f in enumerate(self.theory.world, start=1):
            self.world_list.insert("end", f"{i}. {show(f)}")
        self.defaults_list.delete(0, "end")
        for i, d in enumerate(self.theory.defaults, start=1):
            self.defaults_list.insert("end", f"d{i} : {d}")

    def invalidate(self, message="Théorie modifiée : régénérez les extensions."):
        """La théorie a changé : les anciens résultats ne sont plus valables."""
        self.result = None
        for w in (self.ext_text, self.trace_text, self.query_text):
            _set_text(w, "")
        self.status.set(message)

    def _show_warnings(self, warnings):
        if warnings:
            messagebox.showwarning("Avertissement", "\n".join(warnings))

    # édition W / D
    def add_fact(self):
        try:
            self.theory.add_fact(self.fact_var.get())
        except TheoryError as e:
            messagebox.showerror("Formule incorrecte", str(e))
            return
        self.fact_var.set("")
        self.refresh_lists()
        self.invalidate()

    def remove_fact(self):
        sel = self.world_list.curselection()
        if not sel:
            messagebox.showinfo("Supprimer", "Sélectionnez d'abord une formule.")
            return
        self.theory.remove_fact(sel[0])
        self.refresh_lists()
        self.invalidate()

    def add_default(self):
        text = (f"{self.pre_var.get().strip()} : {self.just_var.get().strip()} "
                f"/ {self.cons_var.get().strip()}")
        try:
            _, warnings = self.theory.add_default(text)
        except TheoryError as e:
            messagebox.showerror("Défaut incorrect", str(e))
            return
        for var in (self.pre_var, self.just_var, self.cons_var):
            var.set("")
        self.refresh_lists()
        self.invalidate()
        self._show_warnings(warnings)

    def remove_default(self):
        sel = self.defaults_list.curselection()
        if not sel:
            messagebox.showinfo("Supprimer", "Sélectionnez d'abord un défaut.")
            return
        self.theory.remove_default(sel[0])
        self.refresh_lists()
        self.invalidate()

    def edit_fact(self):
        """Double-clic : recharge la formule dans le champ pour la corriger."""
        sel = self.world_list.curselection()
        if not sel:
            return
        self.fact_var.set(show(self.theory.world[sel[0]]))
        self.theory.remove_fact(sel[0])
        self.refresh_lists()
        self.invalidate("Modifiez la formule puis cliquez « Ajouter formule ».")

    def edit_default(self):
        """Double-clic : recharge le défaut dans les champs pour le corriger."""
        sel = self.defaults_list.curselection()
        if not sel:
            return
        d = self.theory.defaults[sel[0]]
        self.pre_var.set("" if d.prerequisite is None else show(d.prerequisite))
        self.just_var.set(", ".join(show(j) for j in d.justifications))
        self.cons_var.set(show(d.consequent))
        self.theory.remove_default(sel[0])
        self.refresh_lists()
        self.invalidate("Modifiez le défaut puis cliquez « Ajouter défaut ».")

    def check_world(self):
        try:
            ok = world_is_consistent(self.theory)
        except ReasonerError as e:
            messagebox.showerror("Calcul impossible", str(e))
            return
        if ok:
            messagebox.showinfo("Cohérence de W", "W est cohérent.")
        else:
            messagebox.showwarning("Cohérence de W",
                                   "W est INCOHÉRENT : tout est dérivable.")

    # extensions
    def generate(self):
        try:
            self.result = compute_extensions(self.theory)
        except (ReasonerError, TheoryError) as e:
            self.result = None
            messagebox.showerror("Calcul impossible", str(e))
            return False
        r = self.result
        _set_text(self.ext_text, self._format_extensions())
        if r.extensions:
            trace = "\n\n".join(format_trace(e) for e in r.extensions)
        else:
            trace = ("Aucune extension : tout processus a été rejeté par la "
                     "vérification finale\n(une justification est contredite "
                     "par la conclusion d'un défaut appliqué).")
        _set_text(self.trace_text, trace, color_lines=True)
        _set_text(self.query_text, "")
        self.notebook.select(0)
        self.status.set(f"{len(r.extensions)} extension(s) calculée(s).")
        return True

    def _format_extensions(self):
        r = self.result
        n = len(r.extensions)
        if n == 0:
            return "Aucune extension."
        lines = [f"{n} extension{'s' if n > 1 else ''}  "
                 f"({len(r.defaults)} défaut(s) fermé(s) après instanciation)", ""]
        for e in r.extensions:
            lines.append(f"{e.name} = {e.describe()}")
            if e.consistent:
                lines.append("   littéraux : " + (", ".join(e.literals()) or "aucun"))
            else:
                lines.append("   (incohérente : tout est dérivable)")
            lines.append("   défauts appliqués : "
                         + (", ".join(d.label for d in e.applied) or "aucun"))
            lines.append("")
        return "\n".join(lines)

    def query(self, mode):
        if self.result is None and not self.generate():
            return
        try:
            answer = self.result.query(self.phi_var.get())
        except (TheoryError, ReasonerError) as e:
            messagebox.showerror("Formule incorrecte", str(e))
            return
        verdict = answer.sceptical if mode == "sceptique" else answer.credulous
        head = f"Conséquence {mode} ?  →  {'OUI' if verdict else 'NON'}\n\n"
        _set_text(self.query_text, head + answer.explain())
        self.notebook.select(2)
        self.status.set(f"{mode} : {'OUI' if verdict else 'NON'}")

    # fichiers / exemples
    def _install(self, theory, warnings, path=None, message="Théorie chargée."):
        self.theory = theory
        self.path = path
        self.refresh_lists()
        self.invalidate(message)
        self.generate()                     # on retrouve aussi les extensions
        self._show_warnings(warnings)

    def new_theory(self):
        if ((self.theory.world or self.theory.defaults)
                and not messagebox.askyesno("Nouveau", "Effacer la théorie actuelle ?")):
            return
        self.theory = Theory()
        self.path = None
        self.refresh_lists()
        self.invalidate("Nouvelle théorie.")

    def open_file(self):
        path = filedialog.askopenfilename(
            title="Ouvrir une théorie",
            filetypes=[("Théorie JSON", "*.json"), ("Tous les fichiers", "*.*")])
        if not path:
            return
        try:
            theory, warnings = storage.load_json(path)
        except TheoryError as e:
            messagebox.showerror("Chargement impossible", str(e))
            return
        self._install(theory, warnings, path, f"Chargé : {Path(path).name}")

    def import_text(self):
        path = filedialog.askopenfilename(
            title="Importer un fichier texte",
            filetypes=[("Fichier texte", "*.txt"), ("Tous les fichiers", "*.*")])
        if not path:
            return
        try:
            theory, warnings = storage.load_text(path)
        except TheoryError as e:
            messagebox.showerror("Import impossible", str(e))
            return
        self._install(theory, warnings, None, f"Importé : {Path(path).name}")

    def load_example(self, path):
        try:
            theory, warnings = storage.load_json(path)
        except TheoryError as e:
            messagebox.showerror("Exemple illisible", str(e))
            return
        # path=None : « Enregistrer » ne doit pas écraser l'exemple
        self._install(theory, warnings, None, f"Exemple : {path.stem}")

    def export_results(self):
        """Exporte la théorie, les extensions et la trace dans un fichier texte."""
        if self.result is None and not self.generate():
            return
        path = filedialog.asksaveasfilename(
            title="Exporter les résultats", defaultextension=".txt",
            filetypes=[("Fichier texte", "*.txt")])
        if not path:
            return
        parts = ["THÉORIE", "W :"]
        parts += [f"  {show(f)}" for f in self.theory.world]
        parts += ["D :"]
        parts += [f"  d{i} : {d}" for i, d in enumerate(self.theory.defaults, start=1)]
        parts += ["", "EXTENSIONS", self.ext_text.get("1.0", "end").strip(),
                  "", "TRACE", self.trace_text.get("1.0", "end").strip()]
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(parts) + "\n")
        except OSError as e:
            messagebox.showerror("Export impossible", str(e))
            return
        self.status.set(f"Résultats exportés : {Path(path).name}")

    def save_file(self):
        path = self.path or filedialog.asksaveasfilename(
            title="Enregistrer la théorie", defaultextension=".json",
            filetypes=[("Théorie JSON", "*.json")])
        if not path:
            return
        if self.result is None:             
            self.generate()
        try:
            storage.save_json(self.theory, path, self.result)
        except OSError as e:
            messagebox.showerror("Enregistrement impossible", str(e))
            return
        self.path = path
        self.status.set(f"Enregistré : {Path(path).name}")


def run():
    App().mainloop()
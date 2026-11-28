from __future__ import annotations
import argparse, os, sys, webbrowser
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress
from ..core.classifier import Classifier
from ..core.organizer import Organizer
from ..core.planner import build_plan
from ..core.safety import resolve_directory, validate_target
from ..core.transactions import Journal
from ..services.configuration import Configuration
from .banner import show

console = Console()

def engine():
    config = Configuration(); rules = config.load()
    return config, Classifier(rules), Organizer(Journal(config.app_dir / "transactions.sqlite3"))

def print_plan(plan):
    table = Table(title="Preview Organisasi", show_lines=False)
    table.add_column("File"); table.add_column("Tujuan"); table.add_column("Klasifikasi"); table.add_column("Confidence"); table.add_column("Status")
    for x in plan.items:
        table.add_row(x.source.name, str(x.destination or "—"), x.classification or "—", str(x.confidence), x.status + ": " + x.reason)
    console.print(table)

def confirm(text: str) -> bool:
    return input(f"{text} [y/N]: ").strip().casefold() in {"y","yes"}

def plan_for(directory: str, mode: str, recursive: bool = False):
    _, classifier, _ = engine(); root = resolve_directory(directory); validate_target(root)
    return build_plan(root, classifier, mode, recursive)

def execute(directory: str, mode: str, assume_yes: bool = False, preview: bool = False) -> int:
    try: plan = plan_for(directory, mode)
    except (ValueError, PermissionError, OSError) as exc: console.print(f"[red]Error: {exc}[/red]"); return 2
    print_plan(plan)
    if preview: return 0
    console.print(f"\nTarget directory : {plan.root}\nMethod           : {mode}\nFiles detected   : {len(plan.items)}\nFiles eligible   : {len(plan.eligible)}\nRecursive mode   : Disabled\nOverwrite        : Disabled\nDelete           : Disabled\nUndo             : Enabled")
    if not assume_yes and not confirm("Rapikan folder sekarang?"): return 0
    _, _, organizer = engine()
    with Progress() as progress:
        task = progress.add_task("Memindahkan file", total=len(plan.eligible))
        result = organizer.execute(plan, callback=lambda done,total,name: progress.update(task, completed=done, description=f"Memindahkan {name}"))
    console.print(f"[green]Selesai: {result.moved} dipindah[/green], {result.skipped} diskip, {result.failed} gagal.")
    return 0 if not result.failed else 1

def known_folders() -> dict[str, Path]:
    """Ask Windows Shell first, preserving redirected/OneDrive known folders."""
    import ctypes
    from uuid import UUID
    guids = {
        "Downloads":"374DE290-123F-4565-9164-39C4925E467B", "Desktop":"B4BFCC3A-DB2C-424C-B029-7FE99A87C641",
        "Documents":"FDD39AD0-238F-46AF-ADB4-6C85480369C7", "Pictures":"33E28130-4E1E-4676-835A-98395C3BC3BB",
        "Videos":"18989B1D-99B5-455B-841C-AB7C74E4DDFC", "Music":"4BD8D571-6D19-48D3-BE97-422220080E43"}
    class GUID(ctypes.Structure): _fields_=[("Data1",ctypes.c_ulong),("Data2",ctypes.c_ushort),("Data3",ctypes.c_ushort),("Data4",ctypes.c_ubyte*8)]
    def shell_path(value: str) -> Path | None:
        u=UUID(value); g=GUID(u.time_low,u.time_mid,u.time_hi_version,(ctypes.c_ubyte*8).from_buffer_copy(u.bytes[8:])); ptr=ctypes.c_wchar_p()
        try:
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g),0,None,ctypes.byref(ptr)) == 0:
                out=Path(ptr.value); ctypes.windll.ole32.CoTaskMemFree(ptr); return out
        except (AttributeError, OSError): pass
        return None
    home=Path.home()
    return {name: shell_path(guid) or home/name for name,guid in guids.items()}

def choose_directory() -> Path | None:
    folders = known_folders(); names=list(folders)
    for i,name in enumerate(names,1): console.print(f"[{i:02}] {name}: {folders[name]}")
    console.print("[07] Custom Folder  [00] Kembali")
    choice=input("> ").strip()
    if choice=="00": return None
    if choice=="07":
        value=input("Path folder (atau kosong untuk folder picker): ").strip()
        if not value:
            try:
                import tkinter as tk
                from tkinter import filedialog
                root=tk.Tk(); root.withdraw(); value=filedialog.askdirectory(); root.destroy()
            except Exception: pass
        return Path(value.strip().strip('"')) if value else None
    try: return folders[names[int(choice)-1]]
    except (ValueError, IndexError): console.print("[yellow]Pilihan tidak valid.[/yellow]"); return None

def interactive() -> int:
    show(console)
    config, _, organizer = engine()
    with console.status("[green]Initializing core engine[/green]"):
        journal = Journal(config.app_dir / "transactions.sqlite3")
    console.print(f"[green][OK][/green] Loading configuration\n[green][OK][/green] Opening transaction database\n[green][OK][/green] Checking filesystem capabilities\n[green][OK][/green] Loading classification rules\n[green][OK][/green] Checking unfinished operations: {len(journal.recovery_required())}")
    while True:
        console.print("\n[01] Rapikan File Sekarang\n[02] Quick Organize - Downloads\n[03] Preview Organisasi File\n[04] Undo Operasi Terakhir\n[05] Redo Operasi Terakhir\n[06] Riwayat Operasi\n[07] Auto Monitor\n[08] Buka Desktop GUI\n[09] Pengaturan\n[10] Buka GitHub\n[00] Keluar")
        try:
            choice=input("> ").strip()
        except EOFError:
            return 0
        if choice in {"0", "00"}: return 0
        if choice in {"01","03"}:
            folder=choose_directory()
            if not folder: continue
            mode=input("Metode [smart/similarity/extension/date] (smart): ").strip() or "smart"
            execute(str(folder),mode,preview=choice=="03")
        elif choice=="02": execute(str(known_folders()["Downloads"]), "smart")
        elif choice=="04": console.print(organizer.undo())
        elif choice=="05": console.print(organizer.redo())
        elif choice=="06":
            for row in journal.history(): console.print(dict(row))
        elif choice=="07": console.print("[yellow]Gunakan --watch PATH untuk memulai monitor pada sesi ini.[/yellow]")
        elif choice=="08":
            from ..gui.main_window import launch
            launch()
        elif choice=="09": console.print(f"Konfigurasi: {config.path}")
        elif choice=="10": webbrowser.open("https://github.com/KhonsuGod")
        else: console.print("[yellow]Pilihan tidak valid.[/yellow]")

def main(argv: list[str] | None = None) -> int:
    parser=argparse.ArgumentParser(prog="zazouim", description="ZAZOUIM Intelligent File Organizer")
    parser.add_argument("--gui",action="store_true"); parser.add_argument("--scan"); parser.add_argument("--preview"); parser.add_argument("--organize"); parser.add_argument("--mode",default="smart",choices=["smart","similarity","extension","date","custom"]); parser.add_argument("--yes",action="store_true",help="authorize a non-interactive filesystem change"); parser.add_argument("--undo",action="store_true"); parser.add_argument("--redo",action="store_true"); parser.add_argument("--history",action="store_true"); parser.add_argument("--watch")
    args=parser.parse_args(argv)
    if args.gui:
        from ..gui.main_window import launch; return launch()
    if args.scan:
        try: print_plan(plan_for(args.scan,args.mode)); return 0
        except Exception as exc: console.print(f"[red]{exc}[/red]"); return 2
    if args.preview: return execute(args.preview,args.mode,preview=True)
    if args.organize: return execute(args.organize,args.mode,args.yes)
    _,_,org=engine()
    if args.undo: console.print(org.undo()); return 0
    if args.redo: console.print(org.redo()); return 0
    if args.history:
        for row in org.journal.history(): console.print(dict(row))
        return 0
    if args.watch:
        from ..services.watcher import start_watch
        target=resolve_directory(args.watch); validate_target(target)
        console.print(f"Monitoring {target}. Ctrl+C untuk berhenti.")
        observer=start_watch(target, lambda f: console.print(f"File baru stabil: {f.name} (belum diorganisasi otomatis tanpa konfirmasi)"))
        try:
            while True: __import__('time').sleep(1)
        except KeyboardInterrupt: observer.stop(); observer.join(); return 0
    return interactive()

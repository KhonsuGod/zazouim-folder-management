from __future__ import annotations
import sys
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication, QFileDialog, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QProgressBar, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget
from ..cli.interface import engine
from ..core.planner import build_plan
from ..core.safety import resolve_directory, validate_target

STYLE = """QWidget { background:#0B100E; color:#E4EAE6; font-size:13px; } QPushButton {background:#151C18; border:1px solid #2d4237; padding:8px 12px; border-radius:4px;} QPushButton:hover {border-color:#54DF95;} QProgressBar {border:1px solid #2d4237; text-align:center;} QProgressBar::chunk {background:#54DF95;} QTableWidget {background:#151C18; gridline-color:#29352e;}"""

class WorkThread(QThread):
    progress=Signal(int,int,str); done=Signal(object); failed=Signal(str)
    def __init__(self, plan): super().__init__(); self.plan=plan
    def run(self):
        try:
            _,_,org=engine(); self.done.emit(org.execute(self.plan, callback=lambda a,b,c:self.progress.emit(a,b,c)))
        except Exception as exc: self.failed.emit(str(exc))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("ZAZOUIM v1.0.0 — Intelligent File Organizer"); self.resize(1080,680); self.root=None; self.plan=None; self.thread=None
        box=QWidget(); layout=QVBoxLayout(box); self.setCentralWidget(box)
        title=QLabel("ZAZOUIM  /  INTELLIGENT FILE ORGANIZER"); title.setStyleSheet("font-size:22px;font-weight:bold;color:#54DF95;"); layout.addWidget(title)
        self.status=QLabel("Pilih folder untuk memulai. Organisasi default hanya loose files."); layout.addWidget(self.status)
        row=QHBoxLayout(); self.pick=QPushButton("Pilih Folder (Ctrl+O)"); self.preview=QPushButton("Preview (Ctrl+P)"); self.run=QPushButton("Rapikan Folder Sekarang"); self.undo=QPushButton("Undo (Ctrl+Z)"); self.redo=QPushButton("Redo (Ctrl+Y)")
        for w in (self.pick,self.preview,self.run,self.undo,self.redo): row.addWidget(w)
        layout.addLayout(row); self.progress=QProgressBar(); layout.addWidget(self.progress)
        self.table=QTableWidget(0,6); self.table.setHorizontalHeaderLabels(["Original Filename","Source Path","Proposed Destination","Classification","Confidence","Status"]); self.table.horizontalHeader().setStretchLastSection(True); layout.addWidget(self.table)
        self.pick.clicked.connect(self.select_folder); self.preview.clicked.connect(self.make_preview); self.run.clicked.connect(self.organize); self.undo.clicked.connect(self.do_undo); self.redo.clicked.connect(self.do_redo)
        for shortcut, callback in ((QKeySequence.Open,self.select_folder),(QKeySequence("Ctrl+P"),self.make_preview),(QKeySequence.Undo,self.do_undo),(QKeySequence.Redo,self.do_redo)):
            act=QAction(self); act.setShortcut(shortcut); act.triggered.connect(callback); self.addAction(act)
    def select_folder(self):
        value=QFileDialog.getExistingDirectory(self,"Pilih folder")
        if value:
            try: self.root=resolve_directory(value); validate_target(self.root); self.status.setText(f"Folder terpilih: {self.root}")
            except Exception as exc: QMessageBox.warning(self,"Folder tidak aman",str(exc))
    def make_preview(self):
        if not self.root: return self.select_folder()
        _,classifier,_=engine(); self.plan=build_plan(self.root,classifier,"smart"); self.table.setRowCount(len(self.plan.items))
        for row,item in enumerate(self.plan.items):
            values=(item.source.name,str(item.source),str(item.destination or "—"),item.classification or "—",str(item.confidence),f"{item.status}: {item.reason}")
            for col,value in enumerate(values): self.table.setItem(row,col,QTableWidgetItem(value))
        self.status.setText(f"Preview: {len(self.plan.eligible)} eligible, {len(self.plan.skipped)} diskip. Tidak ada perubahan dibuat.")
    def organize(self):
        if not self.plan: self.make_preview()
        if not self.plan or not self.plan.eligible: return
        if QMessageBox.question(self,"Konfirmasi",f"Pindahkan {len(self.plan.eligible)} file? Tidak ada overwrite atau delete.") != QMessageBox.Yes: return
        self.thread=WorkThread(self.plan); self.thread.progress.connect(self.on_progress); self.thread.done.connect(self.finished); self.thread.failed.connect(lambda e: QMessageBox.critical(self,"Gagal",e)); self.thread.start(); self.run.setEnabled(False)
    def on_progress(self, done,total,name): self.progress.setMaximum(total); self.progress.setValue(done); self.status.setText(f"Memindahkan: {name} ({done}/{total})")
    def finished(self,result): self.run.setEnabled(True); self.status.setText(f"Selesai: {result.moved} dipindah, {result.skipped} diskip, {result.failed} gagal."); self.make_preview()
    def do_undo(self):
        _,_,o=engine(); r=o.undo(); self.status.setText(f"Undo: {r.moved} dikembalikan, {r.skipped} diskip.")
    def do_redo(self):
        _,_,o=engine(); r=o.redo(); self.status.setText(f"Redo: {r.moved} dipindah, {r.skipped} diskip.")

def launch() -> int:
    app=QApplication.instance() or QApplication(sys.argv); app.setStyleSheet(STYLE); window=MainWindow(); window.show(); return app.exec()

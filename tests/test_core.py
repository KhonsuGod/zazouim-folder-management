import json
from pathlib import Path
from zazouim.core.classifier import Classifier, normalize_filename
from zazouim.core.duplicates import find_duplicates
from zazouim.core.organizer import Organizer
from zazouim.core.planner import build_plan
from zazouim.core.safety import has_external_excel_links, should_skip_file
from zazouim.core.transactions import Journal

RULES = {"confidence_threshold":70,"categories":[{"name":"Daily Report","keywords":["daily report"],"priority":100},{"name":"Invoice","keywords":["invoice"],"priority":90}],"extension_categories":{"PDF":[".pdf"],"Excel":[".xlsx"]}}

def write(path: Path, data: bytes=b"x"): path.write_bytes(data); return path

def test_normalization_removes_download_and_month_noise():
    assert normalize_filename("DAILY_REPORT_Agustus (2).xlsx") == "daily report"

def test_smart_plan_groups_known_category_and_leaves_unknown(tmp_path):
    write(tmp_path / "DAILY REPORT AGUSTUS.pdf"); write(tmp_path / "unrelated.txt")
    plan=build_plan(tmp_path,Classifier(RULES))
    assert plan.eligible[0].destination == tmp_path / "Daily Report" / "DAILY REPORT AGUSTUS.pdf"
    assert plan.skipped[0].source.name == "unrelated.txt"

def test_extension_plan_unicode_and_collision(tmp_path):
    write(tmp_path / "Laporan ü.pdf",b"1"); write(tmp_path / "Laporan ü (1).pdf",b"2")
    plan=build_plan(tmp_path,Classifier(RULES),"extension")
    assert len(plan.eligible)==2 and all(x.destination.parent.name=="PDF" for x in plan.eligible)

def test_skips_incomplete_and_office_temp(tmp_path):
    assert should_skip_file(write(tmp_path/"a.crdownload"))
    assert should_skip_file(write(tmp_path/"~$work.xlsx"))

def test_duplicate_finder_hashes_content(tmp_path):
    a=write(tmp_path/"a.txt",b"same"); b=write(tmp_path/"b.txt",b"same"); write(tmp_path/"c.txt",b"different")
    groups=find_duplicates([a,b,tmp_path/"c.txt"])
    assert list(groups.values()) == [[a,b]]

def test_transaction_undo_redo_persists(tmp_path):
    source=write(tmp_path/"Invoice 001.pdf",b"invoice")
    journal=Journal(tmp_path/"state.db"); org=Organizer(journal)
    plan=build_plan(tmp_path,Classifier(RULES)); result=org.execute(plan)
    dest=tmp_path/"Invoice"/source.name
    assert result.moved==1 and dest.exists() and not source.exists()
    assert Organizer(Journal(tmp_path/"state.db")).undo().moved==1 and source.exists()
    assert Organizer(Journal(tmp_path/"state.db")).redo().moved==1 and dest.exists()

def test_undo_conflict_never_overwrites(tmp_path):
    source=write(tmp_path/"Invoice 001.pdf",b"invoice"); org=Organizer(Journal(tmp_path/"state.db")); org.execute(build_plan(tmp_path,Classifier(RULES)))
    write(source,b"existing")
    result=org.undo()
    assert result.skipped==1 and source.read_bytes()==b"existing"

def test_detects_ooxml_external_links(tmp_path):
    import zipfile
    book=tmp_path/"linked.xlsx"
    with zipfile.ZipFile(book,"w") as z: z.writestr("xl/externalLinks/externalLink1.xml", "<x/>")
    assert has_external_excel_links(book)

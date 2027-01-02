"""V2.31.1: real browser E2E, no mocked Python, state or network responses."""
import csv
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE = "http://127.0.0.1:8765/"
OUT = Path("build/v2311-report")
OUT.mkdir(parents=True, exist_ok=True)
results = []
def passed(name, detail=""):
    results.append({"test": name, "status": "PASS", "detail": detail})
    print(f"PASS {name}: {detail}", flush=True)

def completed(page):
    page.wait_for_function(
        "document.getElementById('status').classList.contains('ok') || "
        "document.getElementById('status').classList.contains('error')", timeout=38000)
    assert page.locator("#status").get_attribute("class") == "ok", (
        page.locator("#status").inner_text(), page.locator("#console").inner_text())

def download(page, selector, name):
    with page.expect_download() as download_info:
        page.locator(selector).click()
    item = download_info.value
    dest = OUT / name
    item.save_as(str(dest))
    return dest

def run_example(page, name):
    page.select_option("#example", name)
    page.click("#run")
    completed(page)

def snapshot(page, name):
    return json.loads(download(page, "#exportJson", name + ".json").read_text())

def near(a, b):
    assert abs(a-b) < 1e-8, (a, b)

def probabilities(report):
    return {row[1]: row[4] for row in report["states"] if row[4] > 1e-8}

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
    errors, failed, resources = [], [], {}
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("requestfailed", lambda req: failed.append((req.url, req.failure)))
    page.on("response", lambda r: resources.update({r.url: r.status}))
    page.goto(BASE, wait_until="domcontentloaded")
    completed(page)
    expect(page.locator("#runtimeDetail")).to_contain_text("MicroPython")
    expect(page.locator("#runtimeDot")).to_have_class("dot ready")
    assert any(url.endswith("micropython.wasm") and status==200 for url,status in resources.items()), resources
    b = snapshot(page, "bell")
    near(b["entanglement"]["concurrence"], 1); near(b["entanglement"]["bell_fidelity"],1)
    near(probabilities(b)["00"],.5); near(probabilities(b)["11"],.5)
    assert len(probabilities(b))==2 and sum(x[2] for x in b["measurement"])==1024
    assert b["trace"]["events"]==70 and b["trace"]["profile_count"]==22 and b["trace"]["pulse_count"]==10
    expect(page.locator("#probPlot")).to_contain_text("50.00%")
    passed("Bell automatico e WASM", "2 qubit, concurrence 1, 70 eventi RTIO, 1024 shot")
    page.screenshot(path=str(OUT/"bell-desktop.png"),full_page=True)

    page.click('[data-tab="trace"]')
    expect(page.locator("#traceCounts")).to_contain_text("Eventi RTIO: 70")
    assert page.locator(".pulse").count()==10
    page.locator(".pulse").filter(has_text="XX").click()
    expect(page.locator("#selectedBlock")).to_contain_text("XX")
    expect(page.locator("#selectedBlock")).to_contain_text("0xF")
    page.screenshot(path=str(OUT/"rtio-desktop.png"),full_page=True)
    page.click('[data-tab="native"]')
    assert page.locator("#nativeRows tr").count()==len(b["native"])
    page.click('[data-tab="ions"]')
    assert page.locator("#ionRows tr").count()==2
    passed("Schede risultati", "DDS/RTIO, selezione impulso XX, primitive e ioni")
    page.click('[data-tab="states"]')
    rows=list(csv.DictReader(download(page, "#exportCsv", "bell.csv").open()))
    assert len(rows)==4
    assert "q.cnot" in download(page,"#saveCode","bell.py").read_text()
    passed("Esportazione", "JSON, CSV e codice .py verificati")

    run_example(page,"xx")
    xx=snapshot(page,"xx")
    near(xx["entanglement"]["concurrence"],1)
    near(probabilities(xx)["00"],.5);near(probabilities(xx)["11"],.5)
    passed("XX", "entanglement matematico, due stati")
    run_example(page,"ghz")
    ghz=snapshot(page,"ghz")
    assert len(ghz["states"])==4096 and len(ghz["marginals"])==12 and not ghz["trace"]["available"]
    near(probabilities(ghz)["0"*12],.5);near(probabilities(ghz)["1"*12],.5)
    page.click('[data-tab="ions"]');assert page.locator("#ionRows tr").count()==12
    page.click('[data-tab="states"]')
    page.uncheck("#nonzero");expect(page.locator("#pageInfo")).to_contain_text("4096 stati")
    page.click("#next");expect(page.locator("#pageInfo")).to_contain_text("2/86")
    page.check("#nonzero")
    passed("GHZ12", "4096 ampiezze, 12 ioni, paginazione")
    run_example(page,"toffoli")
    near(probabilities(snapshot(page,"toffoli"))["111"],1)
    passed("Toffoli", "|111> con probabilita 1")
    run_example(page,"qasm")
    qasm=snapshot(page,"qasm")
    assert qasm["trace"]==b["trace"]
    near(qasm["entanglement"]["bell_fidelity"],1)
    passed("OpenQASM", "traccia identica a Bell")
    run_example(page,"single")
    single=snapshot(page,"single");near(single["marginals"][0]["y"],1)
    passed("Rotazioni", "Bloch Y=1")

    # Deterministic repeats; execute arbitrary edited Python.
    page.fill("#code","q=QuantumProgram(2)\nfor i in range(2):\n    q.x(i)\nq.measure(0)\nq.measure(1)\nprint('CUSTOM_OK')")
    page.fill("#shots","17")
    page.locator("#code").press("Control+Enter")
    completed(page)
    custom=snapshot(page,"custom")
    near(probabilities(custom)["11"],1)
    assert sum(x[2] for x in custom["measurement"])==17
    expect(page.locator("#console")).to_contain_text("CUSTOM_OK")
    page.click("#clearConsole");expect(page.locator("#console")).to_have_text("")
    passed("Editor e console", "codice personalizzato e Ctrl+Invio, 17 shot"

    )
    page.fill("#shots","10001");page.click("#run")
    expect(page.locator("#status")).to_contain_text("fuori intervallo")
    page.fill("#shots","")
    page.click("#run");expect(page.locator("#status")).to_contain_text("fuori intervallo")
    page.fill("#shots","1024");page.fill("#code","q=QuantumProgram(2)\nq.x(99)")
    page.click("#run")
    expect(page.locator("#status")).to_contain_text("Errore di esecuzione",timeout=35000)
    expect(page.locator("#resultStatus")).to_contain_text("Ultimi risultati validi")
    passed("Errori", "range, campo vuoto, qubit non valido e mantenimento risultato")
    page.fill("#code","while True:\n    pass")
    page.click("#run")
    expect(page.locator("#status")).to_contain_text("Esecuzione programma",timeout=10000)
    page.click("#stop")
    expect(page.locator("#status")).to_contain_text("Interrotto")
    run_example(page,"bell")
    assert snapshot(page,"bell_rerun")["measurement"]==b["measurement"]
    passed("Interruzione e ripristino", "loop infinito arrestato; Bell ripetibile")
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path=str(OUT/"bell-mobile.png"),full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2"), "mobile overflow"
    passed("Layout mobile", "390 CSS px senza overflow orizzontale globale")
    assert not errors, errors
    # Cancelled worker requests are legitimate during stop; all other responses must succeed.
    assert not [x for x in failed if "ERR_ABORTED" not in str(x)], failed
    assert not [x for x in resources.items() if x[1]>=400], resources
    passed("Console browser", "nessun errore JavaScript non gestito o risorsa HTTP fallita")
    browser.close()
(OUT/"report.json").write_text(json.dumps(results,indent=2,ensure_ascii=False))
print("ALL BROWSER TESTS PASS:",len(results))

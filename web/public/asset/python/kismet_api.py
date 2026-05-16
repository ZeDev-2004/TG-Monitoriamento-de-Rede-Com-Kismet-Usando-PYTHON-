#!/usr/bin/env python3
"""
Kismet Bridge API — Flask
Serve dados do Kismet como JSON para o frontend web.
Rode com: python kismet_api.py
"""

from flask import Flask, jsonify
from flask_cors import CORS
import requests
from requests.auth import HTTPBasicAuth
import warnings
import json

warnings.filterwarnings("ignore")  # Suprime avisos de SSL

# ─────────────────────────────────────────────
#  CONFIGURAÇÕES — ajuste conforme seu ambiente
# ─────────────────────────────────────────────
KISMET_HOST = "192.168.56.103"
KISMET_PORT = 2501
KISMET_USER = "kismet"
KISMET_PASS = "kismet"
USE_HTTPS   = False

BASE_URL = f"{'https' if USE_HTTPS else 'http'}://{KISMET_HOST}:{KISMET_PORT}"
AUTH     = HTTPBasicAuth(KISMET_USER, KISMET_PASS)
HEADERS  = {"Content-Type": "application/json"}

app = Flask(__name__)
CORS(app)  # Permite chamadas do frontend (cross-origin)


def kismet_get(endpoint):
    try:
        r = requests.get(f"{BASE_URL}{endpoint}", auth=AUTH,
                         headers=HEADERS, timeout=8, verify=False)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}


def kismet_post(endpoint, payload, as_form=False):
    """Post data to Kismet.

    Kismet's UI uses form-encoded POSTs (field `json`) for some endpoints
    (e.g., /devices/views/<view>/devices.json). When `as_form=True`, this
    helper sends the payload as form data like the JS UI.
    """

    try:
        if as_form:
            form_data = {"json": json.dumps(payload)}
            r = requests.post(
                f"{BASE_URL}{endpoint}",
                auth=AUTH,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                data=form_data,
                timeout=8,
                verify=False,
            )
        else:
            r = requests.post(
                f"{BASE_URL}{endpoint}",
                auth=AUTH,
                headers=HEADERS,
                json=payload,
                timeout=8,
                verify=False,
            )
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}


# ── Endpoints da Bridge API ──────────────────

@app.route("/api/status")
def status():
    data = kismet_get("/system/status.json")
    if "error" in data:
        return jsonify(data), 500
    return jsonify({
        "version"     : data.get("kismet.system.version", "N/A"),
        "server_name" : data.get("kismet.system.server_name", "N/A"),
        "uptime"      : data.get("kismet.system.uptime", 0),
        "devices"     : data.get("kismet.system.devices", 0),
        "packets_total": data.get("kismet.system.packets.total", 0),
        "packets_rate" : data.get("kismet.system.packets.rate", 0),
    })


@app.route("/api/sources")
def sources():
    data = kismet_get("/datasource/all_sources.json")
    if isinstance(data, dict) and "error" in data:
        return jsonify(data), 500
    fontes = data if isinstance(data, list) else data.get("datasource.list", [])
    result = []
    for f in fontes:
        result.append({
            "name"     : f.get("kismet.datasource.name", "N/A"),
            "interface": f.get("kismet.datasource.interface", "N/A"),
            "running"  : bool(f.get("kismet.datasource.running")),
            "packets"  : f.get("kismet.datasource.num_packets", 0),
        })
    return jsonify(result)


@app.route("/api/wifi")
def wifi():
    payload = {
        "fields": [
            "kismet.device.base.name",
            "kismet.device.base.macaddr",
            "kismet.device.base.channel",
            "kismet.device.base.signal/kismet.common.signal.last_signal",
            "kismet.device.base.manuf",
            "kismet.device.base.packets.total",
            "kismet.device.base.last_time",
            "kismet.device.base.phyname",
        ],
        "sort": "kismet.device.base.last_time",
        "sort_dir": "desc",
        "length": 200,
    }

    # The Kismet UI uses a form-encoded POST parameter named `json`.
    # Using the same format makes the endpoint behave the same way.
    data = kismet_post("/devices/views/all/devices.json", payload, as_form=True)
    if isinstance(data, dict) and "error" in data:
        return jsonify(data), 500

    result = []
    for d in (data.get("data") if isinstance(data, dict) else data) or []:
        if d.get("kismet.device.base.phyname") == "IEEE802.11":
            result.append({
                "ssid"      : d.get("kismet.device.base.name") or "<oculto>",
                "bssid"     : d.get("kismet.device.base.macaddr", "N/A"),
                "channel"   : d.get("kismet.device.base.channel", "?"),
                "signal"    : d.get("kismet.common.signal.last_signal", -100),
                "vendor"    : d.get("kismet.device.base.manuf", "Desconhecido"),
                "packets"   : d.get("kismet.device.base.packets.total", 0),
                "last_seen" : d.get("kismet.device.base.last_time", 0),
            })

    # sort by last_time desc
    result.sort(key=lambda x: x["last_seen"], reverse=True)
    return jsonify(result[:100])


@app.route("/api/devices")
def devices():
    payload = {
        "fields": [
            "kismet.device.base.macaddr",
            "kismet.device.base.phyname",
            "kismet.device.base.type",
            "kismet.device.base.signal/kismet.common.signal.last_signal",
            "kismet.device.base.manuf",
            "kismet.device.base.packets.total",
            "kismet.device.base.last_time",
        ],
        "sort": "kismet.device.base.last_time",
        "sort_dir": "desc",
        "length": 200,
    }

    data = kismet_post("/devices/views/all/devices.json", payload, as_form=True)
    if isinstance(data, dict) and "error" in data:
        return jsonify(data), 500

    result = []
    for d in (data.get("data") if isinstance(data, dict) else data) or []:
        result.append({
            "mac"      : d.get("kismet.device.base.macaddr", "N/A"),
            "phy"      : d.get("kismet.device.base.phyname", "?"),
            "type"     : d.get("kismet.device.base.type", "?"),
            "signal"   : d.get("kismet.device.base.signal/kismet.common.signal.last_signal", -100),
            "vendor"   : d.get("kismet.device.base.manuf", "Desconhecido"),
            "packets"  : d.get("kismet.device.base.packets.total", 0),
            "last_seen": d.get("kismet.device.base.last_time", 0),
        })

    # sort by last_time desc
    result.sort(key=lambda x: x["last_seen"], reverse=True)
    return jsonify(result[:200])


if __name__ == "__main__":
    print("=" * 50)
    print("  Kismet Bridge API rodando em http://localhost:5000")
    print("  Endpoints disponíveis:")
    print("    GET /api/status   — status do servidor")
    print("    GET /api/sources  — fontes de captura")
    print("    GET /api/wifi     — redes Wi-Fi")
    print("    GET /api/devices  — todos os dispositivos")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5000, debug=True)

#!/usr/bin/env python3
"""
Kismet REST API Client
Conecta ao Kismet rodando em máquina virtual e exibe informações de dispositivos/redes.
"""

import requests
import json
import sys
import time
from datetime import datetime
from requests.auth import HTTPBasicAuth


# ─────────────────────────────────────────────
#  CONFIGURAÇÕES — ajuste conforme seu ambiente
# ─────────────────────────────────────────────
KISMET_HOST = "192.168.56.103"   # IP da sua VM (ex: 192.168.56.101 para Host-Only)
KISMET_PORT = 2501              # Porta padrão do Kismet
KISMET_USER = "kismet"          # Usuário (padrão: kismet)
KISMET_PASS = "kismet"          # Senha (definida no kismet_httpd.conf)
USE_HTTPS    = False            # True se tiver SSL configurado

BASE_URL = f"{'https' if USE_HTTPS else 'http'}://{KISMET_HOST}:{KISMET_PORT}"
AUTH     = HTTPBasicAuth(KISMET_USER, KISMET_PASS)
HEADERS  = {"Content-Type": "application/json"}


# ─────────────────────────────────────────────
#  FUNÇÕES DE CONEXÃO
# ─────────────────────────────────────────────

def get(endpoint: str, params: dict = None) -> dict | list | None:
    """Faz uma requisição GET autenticada ao Kismet."""
    url = f"{BASE_URL}{endpoint}"
    try:
        resp = requests.get(url, auth=AUTH, headers=HEADERS,
                            params=params, timeout=10, verify=False)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        print(f"[ERRO] Não foi possível conectar em {url}")
        print("       Verifique o IP da VM, porta e se o Kismet está rodando.")
        return None
    except requests.exceptions.HTTPError as e:
        print(f"[ERRO HTTP] {e}")
        return None
    except Exception as e:
        print(f"[ERRO] {e}")
        return None


def post(endpoint: str, payload: dict = None) -> dict | list | None:
    """Faz uma requisição POST autenticada ao Kismet."""
    url = f"{BASE_URL}{endpoint}"
    try:
        resp = requests.post(url, auth=AUTH, headers=HEADERS,
                             json=payload, timeout=10, verify=False)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"[ERRO] {e}")
        return None


# ─────────────────────────────────────────────
#  FUNÇÕES DE CONSULTA
# ─────────────────────────────────────────────

def testar_conexao() -> bool:
    """Testa se o Kismet está acessível."""
    print(f"\n🔌 Testando conexão com {BASE_URL} ...")
    data = get("/system/status.json")
    if data:
        print("✅ Conexão OK!")
        print(f"   Versão  : {data.get('kismet.system.version', 'N/A')}")
        print(f"   Servidor: {data.get('kismet.system.server_name', 'N/A')}")
        print(f"   Uptime  : {data.get('kismet.system.uptime', 0):.0f}s")
        return True
    return False


def obter_status_sistema() -> None:
    """Exibe informações gerais do sistema Kismet."""
    print("\n📊 STATUS DO SISTEMA")
    print("─" * 50)
    data = get("/system/status.json")
    if not data:
        return
    campos = {
        "Versão"         : "kismet.system.version",
        "Servidor"       : "kismet.system.server_name",
        "Uptime (s)"     : "kismet.system.uptime",
        "Dispositivos"   : "kismet.system.devices",
        "Pacotes/s"      : "kismet.system.packets.rate",
        "Total pacotes"  : "kismet.system.packets.total",
    }
    for label, chave in campos.items():
        valor = data.get(chave, "N/A")
        print(f"  {label:<18}: {valor}")


def listar_fontes() -> None:
    """Lista as fontes de captura (interfaces) ativas no Kismet."""
    print("\n📡 FONTES DE CAPTURA")
    print("─" * 50)
    data = get("/datasource/all_sources.json")
    if not data:
        return
    fontes = data if isinstance(data, list) else data.get("datasource.list", [])
    if not fontes:
        print("  Nenhuma fonte encontrada.")
        return
    for f in fontes:
        nome   = f.get("kismet.datasource.name", "N/A")
        iface  = f.get("kismet.datasource.interface", "N/A")
        tipo   = f.get("kismet.datasource.type_driver", {}).get("kismet.datasource.driver.type", "N/A")
        ativo  = "✅" if f.get("kismet.datasource.running") else "❌"
        pkts   = f.get("kismet.datasource.num_packets", 0)
        print(f"  {ativo} {nome} | iface: {iface} | tipo: {tipo} | pacotes: {pkts}")


def listar_redes_wifi(limite: int = 20) -> list:
    """
    Lista redes Wi-Fi (APs) detectadas.
    Retorna lista de dicts com SSID, BSSID, canal e sinal.
    """
    print(f"\n📶 REDES WI-FI DETECTADAS (top {limite})")
    print("─" * 70)

    # Campos que queremos receber (economia de banda)
    campos = [
        "dot11.device/dot11.device.last_beaconed_ssid",
        "kismet.device.base.macaddr",
        "kismet.device.base.channel",
        "kismet.device.base.signal/kismet.common.signal.last_signal",
        "kismet.device.base.manuf",
        "kismet.device.base.last_time",
        "kismet.device.base.packets.total",
    ]

    payload = {
        "fields"  : campos,
        "regex"   : [["kismet.device.base.phyname", "^IEEE802.11$"]],
        "sort_by" : [["kismet.device.base.last_time", 0]],  # 0 = desc
        "limit"   : limite,
    }

    data = post("/devices/summary/devices.json", payload)
    if not data:
        return []

    dispositivos = data if isinstance(data, list) else []
    redes = []

    print(f"  {'SSID':<30} {'BSSID':<20} {'CH':<5} {'Sinal':<8} {'Fabricante'}")
    print(f"  {'─'*30} {'─'*20} {'─'*5} {'─'*8} {'─'*20}")

    for d in dispositivos:
        ssid    = d.get("dot11.device/dot11.device.last_beaconed_ssid") or "<oculto>"
        bssid   = d.get("kismet.device.base.macaddr", "N/A")
        canal   = d.get("kismet.device.base.channel", "?")
        sinal   = d.get("kismet.device.base.signal/kismet.common.signal.last_signal", "?")
        fab     = d.get("kismet.device.base.manuf", "Desconhecido")
        pkts    = d.get("kismet.device.base.packets.total", 0)

        redes.append({"ssid": ssid, "bssid": bssid, "canal": canal,
                      "sinal": sinal, "fabricante": fab, "pacotes": pkts})
        print(f"  {str(ssid):<30} {str(bssid):<20} {str(canal):<5} {str(sinal)+'dBm':<8} {str(fab)[:20]}")

    print(f"\n  Total encontrado: {len(dispositivos)}")
    return redes


def listar_todos_dispositivos(limite: int = 30) -> None:
    """Lista todos os dispositivos detectados (Wi-Fi, BT, etc.)."""
    print(f"\n📱 TODOS OS DISPOSITIVOS (top {limite})")
    print("─" * 70)

    campos = [
        "kismet.device.base.macaddr",
        "kismet.device.base.phyname",
        "kismet.device.base.type",
        "kismet.device.base.signal/kismet.common.signal.last_signal",
        "kismet.device.base.manuf",
        "kismet.device.base.packets.total",
        "kismet.device.base.last_time",
    ]

    payload = {
        "fields" : campos,
        "sort_by": [["kismet.device.base.last_time", 0]],
        "limit"  : limite,
    }

    data = post("/devices/summary/devices.json", payload)
    if not data:
        return

    dispositivos = data if isinstance(data, list) else []
    print(f"  {'MAC':<20} {'PHY':<15} {'Tipo':<12} {'Sinal':<8} {'Pkts':<8} {'Fabricante'}")
    print(f"  {'─'*20} {'─'*15} {'─'*12} {'─'*8} {'─'*8} {'─'*20}")

    for d in dispositivos:
        mac   = d.get("kismet.device.base.macaddr", "N/A")
        phy   = d.get("kismet.device.base.phyname", "?")
        tipo  = d.get("kismet.device.base.type", "?")
        sinal = d.get("kismet.device.base.signal/kismet.common.signal.last_signal", "?")
        pkts  = d.get("kismet.device.base.packets.total", 0)
        fab   = d.get("kismet.device.base.manuf", "Desconhecido")

        ts = d.get("kismet.device.base.last_time", 0)
        hora = datetime.fromtimestamp(ts).strftime("%H:%M:%S") if ts else "?"

        print(f"  {str(mac):<20} {str(phy):<15} {str(tipo):<12} "
              f"{str(sinal)+'dBm':<8} {str(pkts):<8} {str(fab)[:20]}")


def monitorar_ao_vivo(intervalo: int = 5, ciclos: int = 10) -> None:
    """Monitora dispositivos em tempo real, atualizando a cada N segundos."""
    print(f"\n🔴 MONITORAMENTO AO VIVO (intervalo={intervalo}s, ciclos={ciclos})")
    print("   Pressione Ctrl+C para parar.\n")
    try:
        for i in range(ciclos):
            data = get("/system/status.json")
            if data:
                ts      = datetime.now().strftime("%H:%M:%S")
                devs    = data.get("kismet.system.devices", 0)
                pkts    = data.get("kismet.system.packets.total", 0)
                pkt_s   = data.get("kismet.system.packets.rate", 0)
                print(f"  [{ts}] Dispositivos: {devs:>5} | "
                      f"Pacotes totais: {pkts:>8} | Taxa: {pkt_s:>5} pkt/s")
            time.sleep(intervalo)
    except KeyboardInterrupt:
        print("\n  Monitoramento encerrado.")


def exportar_redes_json(arquivo: str = "redes_kismet.json") -> None:
    """Exporta as redes Wi-Fi para um arquivo JSON."""
    redes = listar_redes_wifi(limite=500)
    if redes:
        with open(arquivo, "w", encoding="utf-8") as f:
            json.dump(redes, f, ensure_ascii=False, indent=2)
        print(f"\n💾 Exportado {len(redes)} redes para '{arquivo}'")


# ─────────────────────────────────────────────
#  MENU INTERATIVO
# ─────────────────────────────────────────────

def menu() -> None:
    opcoes = {
        "1": ("Status do sistema",          obter_status_sistema),
        "2": ("Listar fontes de captura",   listar_fontes),
        "3": ("Listar redes Wi-Fi",         lambda: listar_redes_wifi(20)),
        "4": ("Listar todos dispositivos",  lambda: listar_todos_dispositivos(30)),
        "5": ("Monitoramento ao vivo",      lambda: monitorar_ao_vivo(5, 20)),
        "6": ("Exportar redes para JSON",   exportar_redes_json),
        "0": ("Sair",                       None),
    }

    while True:
        print("\n" + "═" * 50)
        print("  🛡️  KISMET CLIENT — Menu Principal")
        print("═" * 50)
        for k, (desc, _) in opcoes.items():
            print(f"  [{k}] {desc}")
        print("═" * 50)
        escolha = input("  Opção: ").strip()

        if escolha == "0":
            print("\nEncerrando. Até mais! 👋\n")
            sys.exit(0)
        elif escolha in opcoes:
            _, func = opcoes[escolha]
            func()
        else:
            print("  ⚠️  Opção inválida.")


# ─────────────────────────────────────────────
#  PONTO DE ENTRADA
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  Kismet REST API Client — Python")
    print("=" * 50)
    print(f"  Host   : {KISMET_HOST}:{KISMET_PORT}")
    print(f"  Usuário: {KISMET_USER}")

    if not testar_conexao():
        print("\n❌ Não foi possível conectar. Verifique:")
        print("   1. IP/porta do Kismet na VM (KISMET_HOST / KISMET_PORT)")
        print("   2. Credenciais (KISMET_USER / KISMET_PASS)")
        print("   3. Se o Kismet está rodando: sudo kismet -c wlan0")
        print("   4. Se a porta 2501 está acessível da sua máquina host")
        print("      (tente: curl http://<IP_VM>:2501/system/status.json)")
        sys.exit(1)

    menu()
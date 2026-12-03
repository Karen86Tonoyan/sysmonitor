"""
SysMonitor - Network & Process Monitor
Rejestruje ruch sieciowy i procesy w czasie rzeczywistym.
"""

import psutil
import time
import json
import os
import signal
import sys
from datetime import datetime
from collections import defaultdict

LOG_DIR = "logs"
INTERVAL = 2  # sekundy między snapshots
RUNNING = True


def signal_handler(sig, frame):
    global RUNNING
    print("\n[*] Zatrzymywanie monitora...")
    RUNNING = False


signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def ensure_log_dir():
    os.makedirs(LOG_DIR, exist_ok=True)


def get_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_processes():
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'status', 'cpu_percent', 'memory_info', 'username', 'exe', 'create_time']):
        try:
            info = proc.info
            processes.append({
                "pid": info['pid'],
                "name": info['name'],
                "status": info['status'],
                "cpu_pct": round(info['cpu_percent'] or 0, 2),
                "mem_mb": round((info['memory_info'].rss if info['memory_info'] else 0) / 1024 / 1024, 2),
                "user": info['username'],
                "exe": info['exe'],
                "started": datetime.fromtimestamp(info['create_time']).strftime("%H:%M:%S") if info['create_time'] else None
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return sorted(processes, key=lambda x: x['cpu_pct'], reverse=True)


def get_network():
    connections = []
    pid_to_name = {}

    for proc in psutil.process_iter(['pid', 'name']):
        try:
            pid_to_name[proc.pid] = proc.name()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    for conn in psutil.net_connections(kind='inet'):
        try:
            laddr = f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "-"
            raddr = f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "-"
            proc_name = pid_to_name.get(conn.pid, "?") if conn.pid else "system"

            connections.append({
                "pid": conn.pid,
                "process": proc_name,
                "type": "TCP" if conn.type == 1 else "UDP",
                "local": laddr,
                "remote": raddr,
                "status": conn.status
            })
        except Exception:
            pass

    return connections


def get_net_stats():
    stats = psutil.net_io_counters()
    return {
        "bytes_sent_mb": round(stats.bytes_sent / 1024 / 1024, 2),
        "bytes_recv_mb": round(stats.bytes_recv / 1024 / 1024, 2),
        "packets_sent": stats.packets_sent,
        "packets_recv": stats.packets_recv,
        "errin": stats.errin,
        "errout": stats.errout
    }


def save_snapshot(snapshot, filename):
    with open(filename, 'a', encoding='utf-8') as f:
        f.write(json.dumps(snapshot, ensure_ascii=False) + "\n")


def print_summary(snapshot):
    ts = snapshot['timestamp']
    procs = snapshot['processes']
    conns = snapshot['connections']
    net = snapshot['net_stats']

    print(f"\n{'='*60}")
    print(f"  SysMonitor  |  {ts}")
    print(f"{'='*60}")

    print(f"\n[PROCESY] Łącznie: {len(procs)}")
    print(f"  {'PID':>6}  {'CPU%':>6}  {'RAM MB':>8}  NAZWA")
    print(f"  {'-'*45}")
    for p in procs[:10]:
        print(f"  {p['pid']:>6}  {p['cpu_pct']:>6}  {p['mem_mb']:>8}  {p['name']}")
    if len(procs) > 10:
        print(f"  ... i {len(procs)-10} więcej")

    print(f"\n[SIEĆ] Połączenia aktywne: {len(conns)}")
    print(f"  {'PID':>6}  {'PROCES':<18}  {'TYP':>4}  {'LOKALNY':<22}  {'ZDALNY':<22}  STATUS")
    print(f"  {'-'*90}")
    shown = [c for c in conns if c['remote'] != '-'][:10]
    for c in shown:
        print(f"  {str(c['pid'] or '?'):>6}  {c['process']:<18}  {c['type']:>4}  {c['local']:<22}  {c['remote']:<22}  {c['status']}")
    if not shown:
        print("  Brak aktywnych połączeń wychodzących")

    print(f"\n[RUCH] Wysłano: {net['bytes_sent_mb']} MB  |  Odebrano: {net['bytes_recv_mb']} MB  |  Błędy: IN={net['errin']} OUT={net['errout']}")


def main():
    ensure_log_dir()

    date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    proc_log = os.path.join(LOG_DIR, f"processes_{date_str}.jsonl")
    net_log = os.path.join(LOG_DIR, f"network_{date_str}.jsonl")

    print(f"[*] SysMonitor uruchomiony")
    print(f"[*] Logi procesów:  {proc_log}")
    print(f"[*] Logi sieci:     {net_log}")
    print(f"[*] Interval: {INTERVAL}s  |  Ctrl+C = stop\n")

    # Pierwsze wywołanie cpu_percent — inicjalizacja (zawsze zwraca 0)
    psutil.cpu_percent(interval=None)
    for proc in psutil.process_iter(['cpu_percent']):
        try:
            proc.cpu_percent(interval=None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    time.sleep(INTERVAL)

    iteration = 0
    while RUNNING:
        ts = get_timestamp()
        procs = get_processes()
        conns = get_network()
        net = get_net_stats()

        snapshot = {
            "timestamp": ts,
            "iteration": iteration,
            "processes": procs,
            "connections": conns,
            "net_stats": net
        }

        # Zapisz do osobnych plików
        proc_snap = {"timestamp": ts, "iteration": iteration, "processes": procs}
        net_snap = {"timestamp": ts, "iteration": iteration, "connections": conns, "net_stats": net}

        save_snapshot(proc_snap, proc_log)
        save_snapshot(net_snap, net_log)

        print_summary(snapshot)

        iteration += 1
        time.sleep(INTERVAL)

    print(f"\n[*] Monitor zatrzymany. Zapisano {iteration} snapshots.")
    print(f"[*] Logi: {LOG_DIR}/")


if __name__ == "__main__":
    main()

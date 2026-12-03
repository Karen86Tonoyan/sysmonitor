# SysMonitor

Aplikacja monitorująca ruch sieciowy i procesy systemu Windows w czasie rzeczywistym.

## Co robi

- Rejestruje wszystkie **procesy** (PID, nazwa, CPU%, RAM, użytkownik, ścieżka)
- Rejestruje wszystkie **połączenia sieciowe** (TCP/UDP, lokalny/zdalny adres, status, proces)
- Śledzi **statystyki sieci** (wysłane/odebrane MB, błędy pakietów)
- Zapisuje dane w formacie **JSONL** (jeden snapshot per linia)

## Wymagania

```
pip install psutil
```

## Uruchomienie

```bash
python monitor.py
```

## Logi

Pliki zapisywane są w katalogu `logs/`:
- `processes_YYYYMMDD_HHMMSS.jsonl` — snapshots procesów
- `network_YYYYMMDD_HHMMSS.jsonl` — snapshots sieci

## Format danych

### Proces
```json
{"pid": 1234, "name": "chrome.exe", "cpu_pct": 5.2, "mem_mb": 350.1, "status": "running", "user": "PC\\Karen", "exe": "C:\\...\\chrome.exe"}
```

### Połączenie
```json
{"pid": 1234, "process": "chrome.exe", "type": "TCP", "local": "192.168.1.5:50123", "remote": "142.250.0.1:443", "status": "ESTABLISHED"}
```

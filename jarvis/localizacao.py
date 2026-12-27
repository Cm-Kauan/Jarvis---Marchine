"""Onde o computador está, segundo o Windows. Só é usado com a permissão ligada.

A posição fica na memória do programa por meia hora e nunca é gravada. Para saber o
nome da cidade, ela vai arredondada (cerca de 1 km) para o Nominatim, do OpenStreetMap.
"""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass

import httpx

import preferencias

_SCRIPT = """
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Device
$w = New-Object System.Device.Location.GeoCoordinateWatcher('Default')
[void]$w.TryStart($true, [TimeSpan]::FromSeconds(8))
$fim = (Get-Date).AddSeconds(10)
while ($w.Position.Location.IsUnknown -and $w.Permission -ne 'Denied' -and (Get-Date) -lt $fim) { Start-Sleep -Milliseconds 200 }
$l = $w.Position.Location
@{ negada = ("$($w.Permission)" -eq 'Denied'); achou = (-not $l.IsUnknown); lat = "$($l.Latitude.ToString([Globalization.CultureInfo]::InvariantCulture))";
   lon = "$($l.Longitude.ToString([Globalization.CultureInfo]::InvariantCulture))"; metros = "$($l.HorizontalAccuracy.ToString([Globalization.CultureInfo]::InvariantCulture))" } | ConvertTo-Json -Compress
$w.Stop()
"""


class SemLocalizacao(RuntimeError):
    """O texto do erro já é o que deve ser dito."""


@dataclass(frozen=True)
class Lugar:
    latitude: float
    longitude: float
    metros: float
    cidade: str
    estado: str

    @property
    def nome(self) -> str:
        return f"{self.cidade}, {self.estado}" if self.estado and self.estado != self.cidade else self.cidade


_guardado: tuple[float, Lugar] | None = None


def ligada() -> bool:
    return bool(preferencias.ler()["localizacao"])


def _do_windows() -> dict:
    r = subprocess.run(["powershell.exe", "-NoProfile", "-Command", _SCRIPT], capture_output=True, text=True,
                       creationflags=subprocess.CREATE_NO_WINDOW, timeout=30)
    try:
        return json.loads(r.stdout)
    except ValueError:
        raise SemLocalizacao("O Windows não informou a localização deste computador.") from None


def _cidade(lat: float, lon: float) -> tuple[str, str]:
    r = httpx.get("https://nominatim.openstreetmap.org/reverse", timeout=10, headers={"User-Agent": "assistente-de-voz-local/2.1"},
                  params={"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 10, "accept-language": "pt-BR"})
    r.raise_for_status()
    e = r.json().get("address", {})
    return next((e[c] for c in ("city", "town", "municipality", "village", "county") if e.get(c)), ""), e.get("state", "")


def onde() -> Lugar:
    global _guardado
    if not ligada():
        raise SemLocalizacao("A localização está desligada nas permissões. Você pode ligar nas configurações.")
    if _guardado and time.monotonic() - _guardado[0] < 1800:
        return _guardado[1]
    dado = _do_windows()
    if dado["negada"]:
        raise SemLocalizacao("O Windows está com a localização desligada. Ligue em Configurações, Privacidade e segurança, Localização.")
    if not dado["achou"]:
        raise SemLocalizacao("O Windows não conseguiu descobrir a localização agora.")
    lat, lon = round(float(dado["lat"]), 2), round(float(dado["lon"]), 2)
    cidade, estado = _cidade(lat, lon)
    if not cidade:
        raise SemLocalizacao("Achei a posição, mas não o nome da cidade.")
    lugar = Lugar(lat, lon, float(dado["metros"]), cidade, estado)
    _guardado = (time.monotonic(), lugar)
    return lugar


def esquecer() -> None:
    global _guardado
    _guardado = None

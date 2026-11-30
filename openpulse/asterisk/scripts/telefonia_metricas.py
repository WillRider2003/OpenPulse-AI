"""Interpretación de pjsip show channelstats (Asterisk 20) y MOS estimado."""
from dataclasses import dataclass
import re

_CODEC_G711 = {"ulaw", "alaw"}


def _contador(valor: str) -> int:
    return int(valor[:-1]) * 1000 if valor.endswith("K") else int(valor)


@dataclass(frozen=True)
class Canal:
    id: str
    codec: str
    rx: int
    tx: int
    perdida_rx_pct: float
    perdida_tx_pct: float
    jitter_ms: float
    rtt_ms: float

    @property
    def perdida_pct(self) -> float:
        return max(self.perdida_rx_pct, self.perdida_tx_pct)

    @property
    def mos(self) -> float | None:
        if self.codec not in _CODEC_G711:
            return None
        # Retardo boca-oído aproximado: medio RTT, 20 ms de paquetización
        # y un búfer equivalente al doble del jitter máximo observado.
        retardo = self.rtt_ms / 2 + 20 + 2 * self.jitter_ms
        id_ = 0.024 * retardo + 0.11 * max(0, retardo - 177.3)
        ie = 95 * self.perdida_pct / (self.perdida_pct + 25.1)
        r = max(0.0, min(100.0, 93.2 - id_ - ie))
        return round(1 + 0.035*r + 7e-6*r*(r-60)*(100-r), 2)

    def cumple(self) -> bool:
        mos = self.mos
        return (mos is not None and mos >= 4 and self.rtt_ms <= 300
                and self.jitter_ms <= 30 and self.perdida_pct <= 1)


def leer_canales(salida: str) -> list[Canal]:
    """Acepta renglones con RTP bidireccional y RTT RTCP disponible."""
    canales = []
    for linea in salida.splitlines():
        p = linea.split()
        # BridgeId puede estar vacío cuando la llamada es al eco 600.
        if len(p) not in (12, 13) or not re.fullmatch(r"\d+:\d{2}:\d{2}", p[-11]):
            continue
        try:
            rx, rx_lost = map(_contador, p[-9:-7])
            tx, tx_lost = map(_contador, p[-5:-3])
            rx_jitter, tx_jitter, rtt = map(float, (p[-6], p[-2], p[-1]))
        except ValueError:
            continue
        # 0 de RTT o el límite de impresión no acreditan una medición usable.
        if min(rx, tx) <= 0 or min(rx_lost, tx_lost) < 0 or tx_lost > tx or not (
            0 < rtt < 999.999 and 0 <= rx_jitter < 999.999 and 0 <= tx_jitter < 999.999
        ):
            continue
        canales.append(Canal(
            p[-12], p[-10], rx, tx,
            100 * rx_lost / (rx + rx_lost),
            100 * tx_lost / tx,
            max(rx_jitter, tx_jitter) * 1000,
            rtt * 1000,
        ))
    return canales

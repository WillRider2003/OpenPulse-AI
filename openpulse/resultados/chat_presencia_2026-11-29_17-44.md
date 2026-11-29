# Medicion real de Chat y Presencia - SLA (2026-11-29_17-44)

- **Servidor Nextcloud:** `http://localhost:8080`
- **Emisor:** `avallejo` | **Receptor:** `wantaurco`
- **Sala Nextcloud Talk:** `Medicion SLA Chat` (token `rajvrar6`)
- **Muestras por indicador:** 20 mediciones reales cronometradas de extremo a extremo via API OCS.

## Resumen de cumplimiento SLA

| Indicador SLA | Umbral objetivo | Minimo | Promedio | Percentil 95 (p95) | Maximo | Resultado |
|---|---:|---:|---:|---:|---:|---|
| Latencia de entrega de chat (Talk) | <= 2.0 s (p95) | 0.774 s | 1.192 s | **1.325 s** | 6.5 s | **CUMPLE** |
| Propagacion de estado de presencia | <= 5.0 s | 0.739 s | 0.848 s | 1.004 s | **1.093 s** | **CUMPLE** |

## Detalle: 20 mensajes de chat (Talk OCS API)

| # | Flujo | Identificador de mensaje | Latencia medida |
|---:|---|---|---:|
| 1 | avallejo -> wantaurco | `SLA-CHAT-1-174330388` | 6500.3 ms (6.5 s) |
| 2 | avallejo -> wantaurco | `SLA-CHAT-2-174337050` | 1192.9 ms (1.193 s) |
| 3 | avallejo -> wantaurco | `SLA-CHAT-3-174338370` | 901.2 ms (0.901 s) |
| 4 | avallejo -> wantaurco | `SLA-CHAT-4-174339393` | 988 ms (0.988 s) |
| 5 | avallejo -> wantaurco | `SLA-CHAT-5-174340513` | 885.8 ms (0.886 s) |
| 6 | avallejo -> wantaurco | `SLA-CHAT-6-174341529` | 835 ms (0.835 s) |
| 7 | avallejo -> wantaurco | `SLA-CHAT-7-174342493` | 1325 ms (1.325 s) |
| 8 | avallejo -> wantaurco | `SLA-CHAT-8-174343945` | 900 ms (0.9 s) |
| 9 | avallejo -> wantaurco | `SLA-CHAT-9-174344973` | 866.7 ms (0.867 s) |
| 10 | avallejo -> wantaurco | `SLA-CHAT-10-174345971` | 854.9 ms (0.855 s) |
| 11 | avallejo -> wantaurco | `SLA-CHAT-11-174346961` | 897.5 ms (0.898 s) |
| 12 | avallejo -> wantaurco | `SLA-CHAT-12-174347987` | 890.3 ms (0.89 s) |
| 13 | avallejo -> wantaurco | `SLA-CHAT-13-174349013` | 837.5 ms (0.838 s) |
| 14 | avallejo -> wantaurco | `SLA-CHAT-14-174349980` | 893.3 ms (0.893 s) |
| 15 | avallejo -> wantaurco | `SLA-CHAT-15-174351009` | 773.8 ms (0.774 s) |
| 16 | avallejo -> wantaurco | `SLA-CHAT-16-174351917` | 821.6 ms (0.822 s) |
| 17 | avallejo -> wantaurco | `SLA-CHAT-17-174352866` | 854.4 ms (0.854 s) |
| 18 | avallejo -> wantaurco | `SLA-CHAT-18-174353848` | 843.3 ms (0.843 s) |
| 19 | avallejo -> wantaurco | `SLA-CHAT-19-174354821` | 827.2 ms (0.827 s) |
| 20 | avallejo -> wantaurco | `SLA-CHAT-20-174355775` | 946.7 ms (0.947 s) |

## Detalle: 20 cambios de presencia (User Status OCS API)

| # | Cambio ejecutado | Verificacion | Latencia medida |
|---:|---|---|---:|
| 1 | avallejo -> `dnd` | Verificado por wantaurco | 867.6 ms (0.868 s) |
| 2 | avallejo -> `away` | Verificado por wantaurco | 814.9 ms (0.815 s) |
| 3 | avallejo -> `online` | Verificado por wantaurco | 804.9 ms (0.805 s) |
| 4 | avallejo -> `dnd` | Verificado por wantaurco | 1092.7 ms (1.093 s) |
| 5 | avallejo -> `away` | Verificado por wantaurco | 1004.4 ms (1.004 s) |
| 6 | avallejo -> `online` | Verificado por wantaurco | 739.3 ms (0.739 s) |
| 7 | avallejo -> `dnd` | Verificado por wantaurco | 922.1 ms (0.922 s) |
| 8 | avallejo -> `away` | Verificado por wantaurco | 806.9 ms (0.807 s) |
| 9 | avallejo -> `online` | Verificado por wantaurco | 986.9 ms (0.987 s) |
| 10 | avallejo -> `dnd` | Verificado por wantaurco | 921 ms (0.921 s) |
| 11 | avallejo -> `away` | Verificado por wantaurco | 762.9 ms (0.763 s) |
| 12 | avallejo -> `online` | Verificado por wantaurco | 785.7 ms (0.786 s) |
| 13 | avallejo -> `dnd` | Verificado por wantaurco | 809.1 ms (0.809 s) |
| 14 | avallejo -> `away` | Verificado por wantaurco | 741 ms (0.741 s) |
| 15 | avallejo -> `online` | Verificado por wantaurco | 826 ms (0.826 s) |
| 16 | avallejo -> `dnd` | Verificado por wantaurco | 833.4 ms (0.833 s) |
| 17 | avallejo -> `away` | Verificado por wantaurco | 820.1 ms (0.82 s) |
| 18 | avallejo -> `online` | Verificado por wantaurco | 813.1 ms (0.813 s) |
| 19 | avallejo -> `dnd` | Verificado por wantaurco | 845.4 ms (0.845 s) |
| 20 | avallejo -> `away` | Verificado por wantaurco | 759.2 ms (0.759 s) |
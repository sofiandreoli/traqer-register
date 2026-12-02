# dashboard

Dashboard de métricas de traQer que le mostramos a Gastón en las weeklies: horas de Clockify, cards de
Jira y uso de IA de traqer-skills (la carpeta `register/` de este repo).

| Archivo | Qué es |
|---|---|
| `index.html` | La página. Se abre directo en el navegador, no necesita servidor |
| `dash.js` | Carga los datos y dibuja la página |
| `datos.js` | Todos los datos juntos, que es lo que lee la página. Lo genera `actualizar.py` |
| `actualizar.py` | Baja las horas de Clockify, las cards de Jira y el registro de traqer-skills, y arma `datos/` y `datos.js` |
| `datos/clockify.json` | Un registro de horas por fila, en hora de Montevideo |
| `datos/ia.json` | Una fila por corrida de traqer-skills, sacada de `../register` |
| `datos/cards.json` | Clave, título, estado y link de cada card del proyecto TES |
| `datos/corte.json` | Fecha de corte y semana de inicio (12/10, la de la primera reunión de seguimiento con Gastón) |
| `datos/ceremonias.json` | Ceremonias que no se cargan en Clockify: Planning y reunión con Gastón, 1 h cada una por persona por semana |
| `datos/pausas.json` | Semanas sin ceremonias, como el viaje del 4 al 15/11 |

`ceremonias.json` y `pausas.json` no los genera el script: se editan a mano cuando cambian las
ceremonias o hay otra semana sin reuniones. Después hay que volver a correr `actualizar.py` para que
entren en `datos.js`.

## Cómo se actualiza

**Desde GitHub (lo normal):** pestaña Actions > *Actualizar dashboard* > *Run workflow*. También
corre sola todos los días a las 6 de Montevideo. Si los datos cambiaron, sube un commit a `main`.

Necesita estos secretos del repo (Settings > Secrets and variables > Actions):

| Secreto | De dónde sale |
|---|---|
| `CLOCKIFY_API_KEY` | Clockify > Profile settings > API. Tiene que ser de un admin del workspace Tesis para ver las horas de todos |
| `JIRA_EMAIL` | El mail de la cuenta de Atlassian |
| `JIRA_API_TOKEN` | https://id.atlassian.com/manage-profile/security/api-tokens |

Sin los de Jira, `cards.json` queda como estaba.

**Desde tu máquina:**

```
CLOCKIFY_API_KEY=... JIRA_EMAIL=... JIRA_API_TOKEN=... python3 -I dashboard/actualizar.py
```

Si no está `CLOCKIFY_API_KEY`, el script la busca en `~/.zshrc`.

## Cómo se ve

Abrir `dashboard/index.html` en el navegador, desde el clone. Se necesita internet para cargar d3.

## Cuando pasemos a Azure DevOps

La clave de card se saca de la descripción de cada registro de Clockify y el script reconoce tanto
`TES-12` como `AB#123`. Solo hay que cambiar `cards()` en `actualizar.py`, que hoy lee Jira.

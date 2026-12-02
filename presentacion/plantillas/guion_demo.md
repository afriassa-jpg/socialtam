# Guion de la presentación y la demo (10 min)

Miércoles 9 de diciembre, 9:00 · Jorge Ruvalcaba y Ángel Frías. Generado por
`python presentacion/generar_presentacion.py`; los valores «en el ensayo» salen de correr `demo.txt` con una copia
renombrada de grande ({ensayo_carpeta}) desde otro directorio, guardada en `resultados/salida_demo_ensayo.txt`.
Con el conjunto sorpresa los ids y números serán otros: `ejemplos` los elige solo.

| Tiempo | Parte | Quién (sugerido) |
|---|---|---|
| 0:00–3:00 | 3 diapositivas de diseño (notas del orador en el .pptx) | Jorge 1 y 3, Ángel 2 |
| 3:00–7:00 | Demo con el conjunto sorpresa | Ángel teclea, Jorge narra; cambian en 5:00 |
| 7:00–10:00 | Preguntas (banco: `presentacion/banco_preguntas.md`) | cualquiera |

## Antes de entrar (preparación, 5 min)

PowerShell en la terminal de VS Code, con la carpeta del repositorio abierta. Letra de la terminal grande
(Ctrl + rueda) y el panel de la terminal maximizado.

```powershell
# 1. Guarda la ruta del repositorio y crea una carpeta de trabajo FUERA del repositorio
$repo = (Get-Location).Path
New-Item -ItemType Directory -Force "$HOME\Desktop\demo_socialtam" | Out-Null

# 2. Ensayo: copia renombrada de grande (simula el conjunto sorpresa)
Copy-Item -Recurse -Force "$repo\datos\grande" "$HOME\Desktop\demo_socialtam\sorpresa_ensayo"

# 3. Ve a la carpeta de trabajo: desde aquí se corre todo (otro directorio que el del código)
cd "$HOME\Desktop\demo_socialtam"

# 4. Salida en UTF-8 al redirigir (si no, los acentos del archivo salen mal)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# 5. Ensayo completo: debe terminar sin ningún «Traceback»
py -3 "$repo\socialtam.py" sorpresa_ensayo --script "$repo\demo.txt" > salida_ensayo.txt
Select-String -Path salida_ensayo.txt -Pattern "Traceback"     # no debe imprimir nada
```

Si `py` no existe, usa `python`. Si `code` no abre archivos desde la terminal, ábrelos con Archivo → Abrir.

Cuando el profesor entregue la carpeta sorpresa, cópiala a `$HOME\Desktop\demo_socialtam` (o usa su ruta tal
cual, entre comillas). En lo que sigue, `sorpresa` es el nombre de esa carpeta.

## Demo (4:00)

Corre la demo completa a un archivo y ábrelo en el editor: cada sección empieza con su comentario `#` de
`demo.txt`, así que se narra bajando por el archivo (Ctrl + F con «# 3.2», «# Extra», etc.).

```powershell
py -3 "$repo\socialtam.py" sorpresa --script "$repo\demo.txt" > salida_demo.txt
code salida_demo.txt
```

Al final, la consola interactiva para una consulta que pida el profesor:

```powershell
py -3 "$repo\socialtam.py" sorpresa
```

| Reloj | Qué mostrar en `salida_demo.txt` | Qué decir | En el ensayo |
|---|---|---|---|
| 3:00 | El comando y el resumen de carga (primeras 8 líneas) | «La carpeta llega como argumento, desde otro directorio. Usuarios, amistades, componentes, aislados, ceros, K = mediana y advertencias por tipo» | {n_g} usuarios, {m_g} amistades, {comp_g} componentes, K = {K_g}, advertencias: ninguna, carga ≈ {t_carga} ms |
| 3:20 | `> ejemplos` | «No conocemos los ids del conjunto sorpresa: `ejemplos` los elige y los guarda como $variables que usa el resto del guion» | hub {ej_hub}, aislado {ej_aislado}, par sin camino {ej_sep_a}–{ej_sep_b}, puente {ej_pte_a}–{ej_pte_b} |
| 3:40 | `# 3.1`: `separacion` y `ksaltos` | «BFS con parada temprana, O(n+m). Bordes: sin camino, a == b da 0, aislado y k = 0 dan lista vacía» | {ej_sol_a}–{ej_sol_b}: 1; {ej_sep_a}–{ej_sep_b}: sin camino |
| 4:05 | `# 3.2`: `solida ... -v` | «Dijkstra con −ln p. Aquí la cadena más sólida tiene más saltos que la más corta: cada salto muestra interacciones y p(e)» | {ej_sol_a} → {ej_sol_b}: {ej_sol_saltos} saltos contra {ej_sol_bfs}, solidez {ej_sol_val} |
| 4:35 | `# 3.3`: `troncal` | «Prim con −w reiniciado por componente: amistades = n − componentes; el aislado es un árbol sin amistades; la lista completa queda en CSV» | peso {troncal_peso_g}, {troncal_m_g} amistades, {arboles_g} árboles |
| 4:50 | `# 3.4`: `sugerir` | «Contador hash sobre amigos de amigos, orden (−en común, id). El hub es el peor caso» | hub: {ej_sug_hub_c} candidatos |
| 5:00 | `# 3.5`: `buscar` | «Trie sobre el nombre normalizado: `{ej_prefijo}` encuentra a Óscar, sin acento ni mayúscula» | {ej_prefijo_r} ids |
| 5:15 | `# 3.6`: `ranking` | «AVL con clave (−grado, id): el recorrido en orden es el ranking; empate, menor id» | top: ({hub_g}, {hub_grado_g}) |
| 5:30 | `# Actualizar la red` | «Agregar al aislado sube al hub en el ranking y conecta al aislado; al eliminar, vuelve. Quitar el puente deja sin camino; lo reponemos con 0 interacciones: sigue siendo amistad» | sin camino tras eliminar {ej_pte_a}–{ej_pte_b}; 1 salto al reponerla |
| 5:55 | `# Bordes de actualizar` | «Autoamistad, ya son amigos, no son amigos, id inexistente, negativas: mensaje, sin tocar el grafo» | 5 líneas `Error:` |
| 6:10 | `# Extra` | «El temario que lo obligatorio no cubre: aleatorizado (comunidades y Q), DFS (Tarjan: puentes con usuarios separados), probabilístico (Bloom de descartes) y programación dinámica (cadenas mínimas)» | {demo_com_grupos} grupos, Q = {demo_com_Q}; {crit_puentes} puentes |
| 6:40 | `# Entradas inválidas` | «Ninguna entrada da traceback» | 3 mensajes |
| 6:45 | Consola interactiva | Pedir al profesor dos ids: `solida a b -v` y `separacion a b -v` | — |

Si algo falla en vivo: el comando responde `Error: ...` y la consola sigue; decir qué validación lo detuvo.
Si la carpeta sorpresa no tiene un caso (por ejemplo, ningún aislado), `ejemplos` lo dice y el comando que usa esa
variable da un error claro: es un resultado correcto, no una falla.

## Preguntas probables sobre la demo

- Los números de `comunidades` y las ★ de `criticas` en la demo difieren del reporte porque la demo repone el puente
  con 0 interacciones antes del extra (pregunta 37 del banco).
- `troncal_demo.csv` queda en la carpeta de trabajo, no en el repositorio.

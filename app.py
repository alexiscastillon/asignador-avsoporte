import os
import requests
from datetime import datetime, timezone, timedelta
from urllib.parse import quote
from flask import Flask, render_template_string, jsonify, request

app = Flask(__name__)

# --- CREDENCIALES FIREBASE ---
FIREBASE_URL = os.environ.get('FIREBASE_URL', 'https://asignador-avsoporte-default-rtdb.firebaseio.com/estado.json')

EQUIPO_AV = [
    {"nombre": "Alexis Castillon", "alias": "el alexis"},
    {"nombre": "Marien Gricel", "alias": "la gricel"},
    {"nombre": "De Yullis Nicolas", "alias": "el nico"}
]

DEFAULT_TAGS = {
    "ARCIBA": ["-C:Arciba-Pagos", "-C:Arciba-PagosInt.Resarcitorio/Retardo", "-C:Arciba-DDJJ", "-C:Arciba-PFP-Plan-C.A", "-C:Arciba-Mal-Escalado"],
    "AUTOMOTOR": ["-C:Automotor-PFP-Pagos", "-C:Automotor-PFP-Plan", "-C:Automotor-Padron", "-C:Automotor-PFP-Plan-C.A", "-C:Automotor-Mal-Escalado"],
    "ABL": ["-C:ABL-Padron", "-C:ABL-PFP-Pagos", "-C:ABL-PFP-Plan", "-C:ABL-PFP-Plan-C.A", "-C:ABL-Mal-Escalado"],
    "CONVENIO MULTILATERAL (CM)": ["-C:CM-PFP-Pagos", "-C:CM-Pagos", "-C:CM-DDJJ", "-C:CM-CompensacionesAutomáticas", "-C:CM-PFP-Plan", "-C:CM-PFP-Plan-C.A", "-C:CM-Mal-Escalado", "-C:CM-DevoluciónSAF", "-C:CM-Padron-Update"],
    "CONTRIBUYENTES LOCALES (CL)": ["-C:CL-PFP-Pagos", "-C:CL-CuentaCorriente", "-C:CL-CompensacionesAutomáticas", "-C:CL-Pagos", "-C:CL-PFP-Plan", "-C:CL-PFP-Plan-C.A", "-C:CL-Mal-Escalado"],
    "REGIMEN SIMPLIFICADO (RS)": ["-C:RS-CuentaCorriente", "-C:RS-PFP-Pagos", "-C:RS-PFP-Plan", "-C:RS-PFP-Plan-C.A", "-C:RS-Mal-Escalado"],
    "SELLOS": ["-C:SELLOS-Pagos", "-C:SELLOS-PFP-Plan", "-C:SELLOS-PFP-Pagos", "-C:SELLOS-Mal-Escalado"]
}

def obtener_estado_nube():
    try:
        res = requests.get(FIREBASE_URL, timeout=5)
        if res.status_code == 200:
            data = res.json()
            if data is not None:
                if 'fotos' not in data: data['fotos'] = {p["nombre"]: "" for p in EQUIPO_AV}
                if 'tags' not in data: data['tags'] = DEFAULT_TAGS
                return data
    except Exception as e:
        print("Error consultando Firebase desde Render:", e)
    
    return {
        "ultimo_indice": -1,
        "conteo_diario": {p["nombre"]: 0 for p in EQUIPO_AV},
        "conteo_mensual": {p["nombre"]: 0 for p in EQUIPO_AV},
        "fotos": {p["nombre"]: "" for p in EQUIPO_AV},
        "tags": DEFAULT_TAGS,
        "log_actividad": ["🟢 Tablero en línea. Esperando ejecuciones de la red local..."]
    }

def guardar_estado_nube(estado):
    try:
        requests.put(FIREBASE_URL, json=estado, timeout=5)
    except Exception as e:
        print("Error al guardar en Firebase desde Render:", e)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>AV-Soporte | Tablero de Control</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Plus Jakarta Sans', sans-serif; background-color: #faf8f5; color: #2d2b2a; }
        .card-shadow { box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05); }
    </style>
</head>
<body class="p-4 md:p-8">
    <div class="max-w-6xl mx-auto space-y-6">
        
        <div class="text-center space-y-2">
            <h1 class="text-3xl font-extrabold text-[#7c2d12]">🤖 Asignador Automático AV-Soporte</h1>
            <p class="text-sm text-[#9a3412] font-semibold">Lunes a Viernes de 09:00 a 18:00 hs | Frecuencia: Cada 1 minuto (Refresco web: Cada 10 min)</p>
            <span class="inline-block px-3 py-1 bg-emerald-100 text-emerald-800 font-bold text-xs rounded-full uppercase tracking-wider border border-emerald-300">
                🟢 TABLERO EN TIEMPO REAL
            </span>
        </div>

        <!-- Tarjetas del Equipo -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
            {% for p in integrantes %}
            <div class="bg-white p-6 rounded-2xl card-shadow text-center relative flex flex-col items-center {{ 'border-4 border-emerald-500 ring-4 ring-emerald-100' if loop.index0 == turno_idx else 'border border-amber-100' }}">
                {% if loop.index0 == turno_idx %}
                <span class="absolute -top-3 px-3 py-1 bg-emerald-500 text-white font-bold text-[10px] rounded-full uppercase tracking-wider shadow">
                    👉 Le toca el próximo ticket
                </span>
                {% endif %}
                <div class="relative group cursor-pointer mb-3" onclick="triggerFoto('{{ p.nombre }}')">
                    <img id="img-{{ loop.index0 }}" src="{{ estado.fotos.get(p.nombre) or '' }}" 
                         class="w-24 h-24 rounded-full object-cover border-4 border-amber-400 bg-amber-50 flex items-center justify-center font-bold text-2xl text-amber-800 {{ 'hidden' if not estado.fotos.get(p.nombre) else '' }}">
                    
                    <div id="avatar-{{ loop.index0 }}" class="w-24 h-24 rounded-full border-4 border-amber-400 bg-amber-500 text-white flex items-center justify-center font-bold text-2xl uppercase {{ 'hidden' if estado.fotos.get(p.nombre) else '' }}">
                        {{ p.nombre[:2] }}
                    </div>

                    <div class="absolute inset-0 bg-black/40 rounded-full opacity-0 group-hover:opacity-100 flex items-center justify-center text-white text-xs font-bold transition-opacity">
                        📷 Cambiar
                    </div>
                </div>
                <input type="file" id="file-{{ p.nombre }}" class="hidden" accept="image/*" onchange="subirFoto(event, '{{ p.nombre }}')">

                <h3 class="font-bold text-lg text-slate-800 mb-1">{{ p.alias }}</h3>
                <p class="text-xs text-slate-400 font-medium mb-3">{{ p.nombre }}</p>

                <div class="w-full bg-amber-50/60 rounded-xl p-3 border border-amber-100 mt-auto">
                    <span class="text-xs text-amber-800/60 font-semibold block uppercase">Hoy / Mes</span>
                    <span class="text-2xl font-extrabold text-amber-900">
                        {{ estado.conteo_diario.get(p.nombre, 0) }} / {{ estado.conteo_mensual.get(p.nombre, 0) }}
                    </span>
                </div>
            </div>
            {% endfor %}
        </div>

        <!-- Botones de Acción -->
        <div class="bg-white p-6 rounded-2xl border border-amber-100 card-shadow flex flex-wrap items-center justify-center gap-4">
            <button onclick="simularAsignacion()" class="px-6 py-3 bg-purple-600 hover:bg-purple-700 text-white font-extrabold rounded-xl transition text-sm shadow-md">
                🧪 PROBAR SIMULACIÓN
            </button>
            <button onclick="location.reload()" class="px-6 py-3 bg-amber-600 hover:bg-amber-700 text-white font-extrabold rounded-xl transition text-sm shadow-md">
                🔄 ACTUALIZAR AHORA
            </button>
        </div>

        <!-- Terminal de Logs -->
        <div class="bg-slate-900 rounded-2xl p-4 font-mono text-xs text-amber-400 h-48 overflow-y-auto border border-slate-800 shadow-inner">
            <div class="text-slate-500 mb-2 border-b border-slate-800 pb-1">⚡ Monitoreo de Asignación en Tiempo Real (Desde la Intranet AGIP)</div>
            <div id="terminal-logs" class="space-y-1">
                {% for log in estado.log_actividad %}
                <div>{{ log }}</div>
                {% endfor %}
            </div>
        </div>

        <!-- Tags Categoría -->
        <div class="bg-white p-6 rounded-2xl border border-amber-100 card-shadow space-y-6">
            <div class="flex flex-wrap justify-between items-center gap-3">
                <h2 class="text-lg font-extrabold text-slate-800">🏷️ Tags Cierre de Incidentes (Haz clic para copiar)</h2>
                <button onclick="agregarNuevoGrupo()" class="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white font-extrabold rounded-xl transition text-xs shadow-md">
                    ➕ Nuevo grupo
                </button>
            </div>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6" id="tags-container"></div>
        </div>

        <!-- Ruleta de la Oficina (Limpia, sin letras adentro y con 5 colores) -->
        <div class="bg-white p-6 rounded-2xl border border-amber-100 card-shadow flex flex-col items-center space-y-4">
            <h2 class="text-lg font-extrabold text-slate-800">🎡 Ruleta de la Oficina (¡Probá tu suerte!)</h2>
            
            <div class="relative flex items-center justify-center">
                <!-- Puntero superior -->
                <div class="absolute -top-3 z-10 w-0 h-0 border-l-[14px] border-l-transparent border-r-[14px] border-r-transparent border-t-[24px] border-t-red-600 drop-shadow"></div>
                <canvas id="ruletaCanvas" width="320" height="320" class="rounded-full shadow-lg border-4 border-amber-400 bg-white"></canvas>
            </div>

            <button id="btn-girar" onclick="girarRuleta()" class="px-8 py-3 bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold rounded-xl transition text-sm shadow-md active:scale-95">
                🎲 ¡GIRAR RULETA!
            </button>

            <div id="resultado-ruleta" class="hidden px-4 py-3 bg-amber-100 border border-amber-300 text-amber-900 font-extrabold rounded-xl text-center text-base animate-bounce"></div>
        </div>

    </div>

    <script>
        // Firebase no guarda listas vacías: usamos "" como marcador y lo filtramos acá
        function normalizarTags(raw) {
            const out = {};
            for (const [k, v] of Object.entries(raw || {})) {
                out[k] = (Array.isArray(v) ? v : Object.values(v || {})).filter(t => t);
            }
            return out;
        }

        let tagsData = normalizarTags({{ tags | tojson }});

        function catPorIndice(ci) { return Object.keys(tagsData)[ci]; }

        // Cada cambio se manda al servidor como una acción puntual. El servidor lee los tags
        // actuales de Firebase, aplica SOLO ese cambio y devuelve la lista completa actualizada.
        // Así nunca se pisa lo que agregó otra persona ni se pierde nada si Firebase falla.
        async function accionTags(payload) {
            try {
                const res = await fetch('/api/tags', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (!res.ok || !data.success) {
                    alert('⚠️ ' + (data.error || 'No se pudo guardar. Probá de nuevo.'));
                    return;
                }
                tagsData = normalizarTags(data.tags);
                renderTags();
            } catch (e) {
                alert('⚠️ No se pudo conectar para guardar. No se perdió nada, probá de nuevo.');
            }
        }

        function renderTags() {
            const container = document.getElementById('tags-container');
            container.innerHTML = '';
            Object.entries(tagsData).forEach(([cat, tags], ci) => {
                let tagsHTML = tags.map((t, ti) => `
                    <div class="relative group">
                        <button onclick="copiarTag(this, '${t}')" class="px-2.5 py-1.5 bg-amber-50 hover:bg-amber-100 border border-amber-200 text-amber-900 text-xs font-semibold rounded-lg transition text-left flex items-center gap-1.5">
                            <span>${t}</span>
                            <span class="check-icon hidden text-emerald-600 font-bold">✅</span>
                        </button>
                        <button onclick="eliminarTag(${ci}, ${ti})" title="Eliminar tag" class="absolute -top-2 -right-2 hidden group-hover:flex w-4 h-4 items-center justify-center rounded-full bg-red-500 hover:bg-red-600 text-white text-[10px] font-bold leading-none shadow">×</button>
                    </div>
                `).join('');

                container.innerHTML += `
                    <div class="border border-amber-100 rounded-xl p-4 bg-amber-50/20 space-y-3">
                        <div class="flex justify-between items-center gap-2">
                            <h3 onclick="renombrarGrupo(${ci})" title="Clic para editar el título" class="font-extrabold text-xs text-amber-900 uppercase tracking-wider cursor-pointer hover:underline">${cat} <span class="text-amber-400 font-normal">✏️</span></h3>
                            <div class="flex items-center gap-3 shrink-0">
                                <button onclick="agregarNuevoTag(${ci})" class="text-xs font-bold text-amber-600 hover:text-amber-800 hover:underline">+ Agregar</button>
                                <button onclick="eliminarGrupo(${ci})" title="Eliminar grupo" class="text-xs font-bold text-red-400 hover:text-red-600">🗑️</button>
                            </div>
                        </div>
                        <div class="flex flex-wrap gap-2">${tagsHTML || '<span class="text-xs text-amber-800/50 italic">Sin tags todavía</span>'}</div>
                    </div>
                `;
            });
        }

        function nombreGrupoValido(nombre, actual) {
            if (!nombre) return false;
            if (['.', '#', '$', '[', ']', '/'].some(c => nombre.includes(c))) {
                alert('El título no puede contener los caracteres . # $ [ ] /');
                return false;
            }
            if (nombre !== actual && Object.prototype.hasOwnProperty.call(tagsData, nombre)) {
                alert('Ya existe un grupo con ese título.');
                return false;
            }
            return true;
        }

        async function agregarNuevoGrupo() {
            const val = prompt('Título del nuevo grupo:', '');
            const nombre = val ? val.trim() : '';
            if (!nombreGrupoValido(nombre, null)) return;
            await accionTags({ accion: 'agregar_grupo', grupo: nombre });
        }

        async function renombrarGrupo(ci) {
            const actual = catPorIndice(ci);
            const val = prompt('Nuevo título del grupo:', actual);
            const nombre = val ? val.trim() : '';
            if (!nombre || nombre === actual || !nombreGrupoValido(nombre, actual)) return;
            await accionTags({ accion: 'renombrar_grupo', grupo: actual, nuevo: nombre });
        }

        async function eliminarGrupo(ci) {
            const cat = catPorIndice(ci);
            const n = tagsData[cat].length;
            if (!confirm(`¿Eliminar el grupo "${cat}"${n ? ` y sus ${n} tag(s)` : ''}?`)) return;
            await accionTags({ accion: 'eliminar_grupo', grupo: cat });
        }

        async function eliminarTag(ci, ti) {
            const cat = catPorIndice(ci);
            const tag = tagsData[cat][ti];
            if (!confirm(`¿Eliminar el tag "${tag}" de ${cat}?`)) return;
            await accionTags({ accion: 'eliminar_tag', grupo: cat, tag: tag });
        }

        function copiarTag(btn, texto) {
            navigator.clipboard.writeText(texto);
            const check = btn.querySelector('.check-icon');
            check.classList.remove('hidden');
            setTimeout(() => { check.classList.add('hidden'); }, 1000);
        }

        async function agregarNuevoTag(ci) {
            const categoria = catPorIndice(ci);
            const promptVal = prompt(`Nuevo Tag para ${categoria}:`, "-C:");
            if (promptVal && promptVal.trim() !== "") {
                await accionTags({ accion: 'agregar_tag', grupo: categoria, tag: promptVal.trim() });
            }
        }

        function triggerFoto(nombre) { document.getElementById(`file-${nombre}`).click(); }

        function subirFoto(event, nombre) {
            const file = event.target.files[0];
            if (!file) return;
            const reader = new FileReader();
            reader.onload = async function(e) {
                await fetch('/api/guardar_foto', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ nombre: nombre, foto: e.target.result })
                });
                location.reload();
            };
            reader.readAsDataURL(file);
        }

        async function simularAsignacion() {
            const res = await fetch('/api/simular', { method: 'POST' });
            const data = await res.json();
            alert(`🧪 SIMULACIÓN:\nEl próximo ticket le correspondería a: ${data.siguiente}`);
        }

        // --- OPCIONES Y COLORES DE LA RULETA (SIN TEXTO ADENTRO) ---
        const opcionesRuleta = [
            { color: "#059669", texto: "🍻 PAGATE las chichas 2x1" },
            { color: "#d97706", texto: "🧉 Prepara mates" },
            { color: "#9a3412", texto: "🧃 Compra jugo para los teres" },
            { color: "#2563eb", texto: "😎 Soy bautista" },
            { color: "#dc2626", texto: "🌱 Cambia la yerba" }
        ];

        const canvas = document.getElementById("ruletaCanvas");
        const ctx = canvas.getContext("2d");
        let anguloActual = 0;
        let girando = false;

        function dibujarRuleta() {
            const numOpciones = opcionesRuleta.length;
            const arco = (2 * Math.PI) / numOpciones;
            const radio = canvas.width / 2;

            ctx.clearRect(0, 0, canvas.width, canvas.height);

            for (let i = 0; i < numOpciones; i++) {
                const angulo = anguloActual + i * arco;
                
                // Dibujar sector de color puro sin letras
                ctx.beginPath();
                ctx.fillStyle = opcionesRuleta[i].color;
                ctx.moveTo(radio, radio);
                ctx.arc(radio, radio, radio - 4, angulo, angulo + arco);
                ctx.lineTo(radio, radio);
                ctx.fill();
                ctx.strokeStyle = "#ffffff";
                ctx.lineWidth = 3;
                ctx.stroke();
            }

            // Centro decorativo blanco con borde dorado
            ctx.beginPath();
            ctx.arc(radio, radio, 26, 0, 2 * Math.PI);
            ctx.fillStyle = "#ffffff";
            ctx.fill();
            ctx.lineWidth = 4;
            ctx.strokeStyle = "#fbbf24";
            ctx.stroke();
        }

        function girarRuleta() {
            if (girando) return;
            girando = true;
            const resDiv = document.getElementById("resultado-ruleta");
            resDiv.classList.add("hidden");

            const vueltasCompletas = (Math.floor(Math.random() * 5) + 6) * 2 * Math.PI;
            const anguloDestino = anguloActual + vueltasCompletas + (Math.random() * 2 * Math.PI);
            
            const duracion = 4000;
            const inicio = performance.now();
            const anguloInicial = anguloActual;

            function animar(tiempoActual) {
                const transcurrido = tiempoActual - inicio;
                const progreso = Math.min(transcurrido / duracion, 1);
                const easeOut = 1 - Math.pow(1 - progreso, 3);

                anguloActual = anguloInicial + (anguloDestino - anguloInicial) * easeOut;
                dibujarRuleta();

                if (progreso < 1) {
                    requestAnimationFrame(animar);
                } else {
                    girando = false;
                    calcularGanador();
                }
            }
            requestAnimationFrame(animar);
        }

        function calcularGanador() {
            const numOpciones = opcionesRuleta.length;
            const arco = (2 * Math.PI) / numOpciones;
            
            const anguloMod = (anguloActual % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI);
            const puntero = (1.5 * Math.PI - anguloMod + 2 * Math.PI) % (2 * Math.PI);
            const indiceGanador = Math.floor(puntero / arco) % numOpciones;
            
            const ganadora = opcionesRuleta[indiceGanador];
            const resDiv = document.getElementById("resultado-ruleta");
            resDiv.textContent = `🎉 Resultado: ${ganadora.texto}`;
            resDiv.classList.remove("hidden");
        }

        dibujarRuleta();
        renderTags();
        
        // Refresco automático cada 10 minutos (600.000 ms)
        setInterval(() => location.reload(), 600000);
    </script>
</body>
</html>
"""

@app.route('/')
def home():
    estado = obtener_estado_nube()
    estado.setdefault('conteo_diario', {})
    estado.setdefault('conteo_mensual', {})
    # Si el robot todavía no corrió hoy, el "Hoy" arranca en 0 (Render está en UTC, se usa hora de Argentina)
    hoy = datetime.now(timezone(timedelta(hours=-3))).strftime("%Y-%m-%d")
    if estado.get('fecha_operacion') != hoy:
        estado['conteo_diario'] = {p["nombre"]: 0 for p in EQUIPO_AV}
    # A quién le toca el próximo ticket
    turno_idx = (estado.get('ultimo_indice', -1) + 1) % len(EQUIPO_AV)
    try:
        tags = leer_tags()
    except Exception:
        tags = _limpiar_tags(estado.get('tags')) or DEFAULT_TAGS
    return render_template_string(HTML_TEMPLATE, integrantes=EQUIPO_AV, estado=estado, turno_idx=turno_idx, tags=tags)

@app.route('/api/guardar_foto', methods=['POST'])
def api_guardar_foto():
    data = request.json or {}
    nombre, foto = data.get('nombre'), data.get('foto')
    if nombre not in [p["nombre"] for p in EQUIPO_AV] or not foto:
        return jsonify({"success": False}), 400
    # Se guarda SOLO la foto de esa persona, sin tocar el resto del estado
    foto_url = FIREBASE_URL.rsplit('.json', 1)[0] + '/fotos/' + quote(nombre) + '.json'
    try:
        requests.put(foto_url, json=foto, timeout=10)
    except Exception as e:
        print("Error al guardar foto en Firebase desde Render:", e)
        return jsonify({"success": False}), 500
    return jsonify({"success": True})

# --- TAGS: se guardan en "estado/tags" y además en una copia de respaldo fuera de "estado" ---
TAGS_URL = FIREBASE_URL.rsplit('.json', 1)[0] + '/tags.json'
RESPALDO_TAGS_URL = FIREBASE_URL.rsplit('/', 1)[0] + '/respaldo_tags.json'
CARACTERES_PROHIBIDOS = '.#$[]/'

def _limpiar_tags(raw):
    """Convierte lo que devuelve Firebase en {grupo: [tags]} sin los marcadores vacíos."""
    if not isinstance(raw, dict):
        return None
    out = {}
    for grupo, lista in raw.items():
        if isinstance(lista, dict):
            lista = list(lista.values())
        out[grupo] = [t for t in (lista or []) if t]
    return out

def leer_tags():
    """Lee los tags actuales. Si Firebase no responde, lanza excepción (nunca devuelve algo inventado para guardar)."""
    res = requests.get(TAGS_URL, timeout=5)
    res.raise_for_status()
    tags = _limpiar_tags(res.json())
    if tags is None:
        # Si por algún motivo se borraron de "estado", se recuperan del respaldo
        res2 = requests.get(RESPALDO_TAGS_URL, timeout=5)
        res2.raise_for_status()
        tags = _limpiar_tags(res2.json())
    if tags is None:
        tags = {k: list(v) for k, v in DEFAULT_TAGS.items()}
    return tags

def escribir_tags(tags):
    # Firebase borra las listas vacías: "" como marcador para que un grupo sin tags no desaparezca
    payload = {k: (v if v else [""]) for k, v in tags.items()}
    requests.put(TAGS_URL, json=payload, timeout=5).raise_for_status()
    try:
        requests.put(RESPALDO_TAGS_URL, json=payload, timeout=5)
    except Exception as e:
        print("Aviso: no se pudo actualizar el respaldo de tags:", e)

@app.route('/api/tags', methods=['POST'])
def api_tags():
    data = request.json or {}
    accion = data.get('accion')
    grupo = (data.get('grupo') or '').strip()
    tag = (data.get('tag') or '').strip()
    nuevo = (data.get('nuevo') or '').strip()

    for nombre in (grupo, nuevo):
        if any(c in nombre for c in CARACTERES_PROHIBIDOS):
            return jsonify({"success": False, "error": "El título no puede contener . # $ [ ] /"}), 400

    try:
        tags = leer_tags()  # siempre la versión más nueva, para sumar sobre lo que ya hay
    except Exception as e:
        print("Error leyendo tags de Firebase:", e)
        return jsonify({"success": False, "error": "No se pudo leer Firebase. No se guardó nada para no perder datos, probá de nuevo."}), 503

    if accion == 'agregar_tag' and grupo and tag:
        tags.setdefault(grupo, [])
        if tag not in tags[grupo]:
            tags[grupo].append(tag)
    elif accion == 'eliminar_tag' and grupo in tags:
        tags[grupo] = [t for t in tags[grupo] if t != tag]
    elif accion == 'agregar_grupo' and grupo:
        if grupo in tags:
            return jsonify({"success": False, "error": "Ya existe un grupo con ese título.", "tags": tags}), 409
        tags[grupo] = []
    elif accion == 'renombrar_grupo' and grupo in tags and nuevo:
        if nuevo in tags and nuevo != grupo:
            return jsonify({"success": False, "error": "Ya existe un grupo con ese título.", "tags": tags}), 409
        tags = {(nuevo if k == grupo else k): v for k, v in tags.items()}
    elif accion == 'eliminar_grupo' and grupo in tags:
        del tags[grupo]
    else:
        return jsonify({"success": False, "error": "Acción no válida.", "tags": tags}), 400

    try:
        escribir_tags(tags)
    except Exception as e:
        print("Error al guardar tags en Firebase desde Render:", e)
        return jsonify({"success": False, "error": "No se pudo guardar en Firebase, probá de nuevo."}), 503
    return jsonify({"success": True, "tags": tags})

@app.route('/api/simular', methods=['POST'])
def api_simular():
    estado = obtener_estado_nube()
    siguiente_idx = (estado.get('ultimo_indice', -1) + 1) % len(EQUIPO_AV)
    return jsonify({"siguiente": EQUIPO_AV[siguiente_idx]['nombre']})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))

import requests
import random
import os
import json
import re
import unicodedata
import sys
import time

# ─══════════════════════════════════════════════════════════════─
# 📂 CONFIGURACIÓN GLOBAL Y CARPETAS SEPARADAS
# ─══════════════════════════════════════════════════════════════─
CARPETA_CODIGO = os.path.dirname(os.path.abspath(__file__))
CARPETA_BASE = os.path.join(CARPETA_CODIGO, "base_de_datos")
ARCHIVO_DATOS = os.path.join(CARPETA_BASE, "conocimiento.json")

# Cabeceras HTTP: FUERZAN A TODAS LAS WEBS A RESPONDER EN ESPAÑOL
CABECERAS_ES = {
    "User-Agent": "MeteoryIA/2.0 (Termux; Android; Python; es-ES)",
    "Accept-Language": "es-ES, es;q=0.9, *;q=0.5",
    "Accept": "application/json, text/plain, */*"
}

TOTAL_FUENTES = 7  # Usado para el contador animado

# ─══════════════════════════════════════════════════════════════─
# 📁 INICIAR SISTEMA: CREA CARPETAS Y ARCHIVOS SI NO EXISTEN
# ─══════════════════════════════════════════════════════════════─
def iniciar_sistema():
    if not os.path.exists(CARPETA_BASE):
        os.makedirs(CARPETA_BASE)
        print("✅ Carpeta 'base_de_datos' creada correctamente")
    if not os.path.exists(ARCHIVO_DATOS):
        with open(ARCHIVO_DATOS, "w", encoding="utf-8") as f:
            json.dump({}, f)
        print("✅ Archivo de conocimiento creado correctamente")
    print(f"📍 Código y memoria en : {CARPETA_CODIGO}")
    print(f"📍 Base de datos APARTE: {CARPETA_BASE}")

# ─══════════════════════════════════════════════════════════════─
# 💾 GESTIÓN DE LA BASE DE DATOS LOCAL
# ─══════════════════════════════════════════════════════════════─
def cargar_base():
    with open(ARCHIVO_DATOS, "r", encoding="utf-8") as f:
        return json.load(f)

def guardar_en_base(pregunta, respuesta):
    datos = cargar_base()
    clave = pregunta.lower().strip()
    datos[clave] = respuesta
    with open(ARCHIVO_DATOS, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

def es_respuesta_mala(texto):
    """Detecta si una respuesta guardada es un error para volver a buscar"""
    patrones_malos = ["no encontré", "no pude", "intenta con", "ups", "error", "sin información", ""]
    return any(p in texto.lower() for p in patrones_malos)

# ─══════════════════════════════════════════════════════════════─
# 🧹 LIMPIEZA INTELIGENTE DE PREGUNTAS
# ─══════════════════════════════════════════════════════════════─
def quitar_tildes(texto):
    return ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')

def limpiar_pregunta(texto):
    """Elimina 'qué es el', 'definición de', etc. para buscar mejor"""
    t = texto.lower().strip()
    patrones = [
        r"^(qué|que|quién|quien|cuál|cual|donde|dónde|cuando|cuándo|por qué|porque) (es|son|fue|era|será|sera|significa|definen|define) (el|la|los|las|un|una|unos|unas) ",
        r"^(qué|que|quién|quien|cuál|cual) (es|son|fue|era|será|sera|significa|definen|define) ",
        r"^(qué|que) (es|son) ",
        r"^(dime|cuéntame|cuentame|hablame|háblame|explica|explícame|busca|investiga|resume) (sobre|de|acerca de) ",
        r"^(qué|que|quien|quién|cual|cuál) ",
        r"^(el|la|los|las|un|una|unos|unas) ",
        r"[?¿!¡.,;:\"'()\[\]{}]"
    ]
    for p in patrones:
        t = re.sub(p, "", t)
    return t.strip()

# ─══════════════════════════════════════════════════════════════─
# 💬 RESPUESTAS PROPIAS DE LA IA (TONO NORMAL + EMOJIS)
# ─══════════════════════════════════════════════════════════════─
respuestas_propias = {
    "saludos": [
        "¡Hola! 😊 Soy Meteory IA. ¿En qué puedo ayudarte hoy?",
        "Hola 👋. Soy Meteory, lista para buscar y responder tus preguntas.",
        "¡Saludos! 🤖 Soy Meteory IA. Dime qué necesitas saber."
    ],
    "nombre": "Me llamo Meteory IA 🤖. Soy un proyecto creado desde cero que busca información en múltiples fuentes, elige la mejor respuesta y aprende de lo que busca.",
    "creador": "Fui creada por ti 💪, como un proyecto propio de inteligencia artificial sin depender de sistemas externos prehechos.",
    "que_eres": "Soy Meteory IA 🤖. Reviso primero mi propia base de datos; si no sé algo, busco en 7 fuentes de internet diferentes, elijo la respuesta más clara, la resumo levemente y la guardo para la próxima vez.",
    "como_estas": "Funcionando correctamente 😊. Gracias por preguntar. ¿Qué información quieres buscar?",
    "gracias": "De nada 😊. Estoy aquí para ayudarte con lo que necesites.",
    "adios": "Hasta luego 👋. Cuídate y vuelve cuando quieras."
}

# ─══════════════════════════════════════════════════════════════─
# 🔎 DETECTOR DE SALUDOS, DESPEDIDAS Y PREGUNTAS PERSONALES
# ─══════════════════════════════════════════════════════════════─
def es_respuesta_propia(texto):
    t = texto.lower().strip()
    if not t: return "vacio"
    
    # Saludos
    for s in ["hola", "buenos dias", "buenos días", "buenas tardes", "buenas noches", "saludos", "que tal", "qué tal", "buenas"]:
        if t == s or t.startswith(s) or s in t.split():
            return "saludos"
    
    # Despedidas (NUNCA se buscan en internet)
    for d in ["adios", "adiós", "chao", "chau", "hasta luego", "hasta pronto", "nos vemos", "bye", "salir", "exit"]:
        if t == d or t.startswith(d) or d in t.split():
            return "adios"
    
    # Preguntas personales
    claves = {
        "tu nombre": "nombre", "como te llamas": "nombre", "cómo te llamas": "nombre",
        "quien eres": "que_eres", "quién eres": "que_eres", "que eres": "que_eres", "qué eres": "que_eres",
        "quien te creo": "creador", "quién te creó": "creador", "quien te hizo": "creador", "quién te hizo": "creador",
        "como estas": "como_estas", "cómo estás": "como_estas", "que tal estas": "como_estas", "qué tal estás": "como_estas",
        "gracias": "gracias", "muchas gracias": "gracias", "te agradezco": "gracias"
    }
    for p, clave in claves.items():
        if p in t: return clave
    return None

# ─══════════════════════════════════════════════════════════════─
# ⏳ CONTADOR ANIMADO (REEMPLAZA A LOS MENSAJES DE BÚSQUEDA)
# ─══════════════════════════════════════════════════════════════─
contador_actual = 0
def actualizar_contador():
    """Actualiza la MISMA línea en pantalla con el progreso actual"""
    global contador_actual
    contador_actual += 1
    # \r = vuelve al principio de la línea y SOBRESCRIBE (nueva línea)
    sys.stdout.write(f"\r🔎 Buscando información... [ {contador_actual} / {TOTAL_FUENTES} fuentes procesadas ] ⏳   ")
    sys.stdout.flush()

def reiniciar_contador():
    global contador_actual
    contador_actual = 0

def finalizar_contador():
    """Borra la línea del contador para que no se vea en la respuesta final"""
    sys.stdout.write("\r" + " " * 70 + "\r")
    sys.stdout.flush()

# ─══════════════════════════════════════════════════════════════─
# 🌐 MÓDULOS DE BÚSQUEDA EN LAS 7 FUENTES (TODAS EN ESPAÑOL)
# ─══════════════════════════════════════════════════════════════─
# Cada función devuelve: (texto_encontrado, nombre_fuente, puntuacion_base)
# o (None, nombre_fuente, 0) si no encuentra nada

def buscar_wikipedia(consulta):
    """🔵 1. Wikipedia ESPAÑOL (mejor fuente para definiciones)"""
    actualizar_contador()
    try:
        url = f"https://es.wikipedia.org/w/api.php?action=query&list=search&srsearch={consulta}&format=json&srlimit=2"
        r = requests.get(url, headers=CABECERAS_ES, timeout=8)
        if r.status_code != 200: return (None, "Wikipedia", 0)
        res = r.json().get("query", {}).get("search", [])
        if not res: return (None, "Wikipedia", 0)
        
        titulo = res[0]["title"]
        url2 = f"https://es.wikipedia.org/api/rest_v1/page/summary/{titulo.replace(' ', '_')}"
        r2 = requests.get(url2, headers=CABECERAS_ES, timeout=8)
        if r2.status_code != 200: return (None, "Wikipedia", 0)
        info = r2.json()
        
        if "extract" in info and len(info["extract"]) > 50:
            texto = info["extract"]
            if "description" in info and info["description"]:
                texto = f"{info['description'].capitalize()}. {texto}"
            return (texto, "Wikipedia", 5)  # +5 base = prioridad alta
        return (None, "Wikipedia", 0)
    except:
        return (None, "Wikipedia", 0)

def buscar_duckduckgo(consulta):
    """🟢 2. DuckDuckGo FUERZADO A ESPAÑOL"""
    actualizar_contador()
    try:
        url = f"https://api.duckduckgo.com/?q={consulta}&format=json&no_html=1&skip_disambig=1&lang=es_ES&kl=es-ES"
        r = requests.get(url, headers=CABECERAS_ES, timeout=8)
        datos = r.json()
        texto = ""
        if datos.get("AbstractText") and len(datos["AbstractText"]) > 50:
            texto = datos["AbstractText"]
        if datos.get("RelatedTopics"):
            for t in datos["RelatedTopics"][:2]:
                if "Text" in t and len(t["Text"]) > 50 and t["Text"] not in texto:
                    texto += " " + t["Text"]
        if len(texto) > 80:
            return (texto.strip(), "DuckDuckGo", 4)
        return (None, "DuckDuckGo", 0)
    except:
        return (None, "DuckDuckGo", 0)

def buscar_google_books(consulta):
    """📖 3. Google Books SOLO EN ESPAÑOL"""
    actualizar_contador()
    try:
        url = f"https://www.googleapis.com/books/v1/volumes?q={consulta}&langRestrict=es&maxResults=2&printType=books"
        r = requests.get(url, headers=CABECERAS_ES, timeout=8)
        if r.status_code != 200: return (None, "Google Books", 0)
        libros = r.json().get("items", [])
        if not libros: return (None, "Google Books", 0)
        textos = []
        for lib in libros[:2]:
            info = lib.get("volumeInfo", {})
            desc = info.get("description", "")
            if len(desc) > 40:
                textos.append(f"Según el libro '{info.get('title','?')}': {desc}")
        if textos:
            return (" ".join(textos), "Google Books", 3)
        return (None, "Google Books", 0)
    except:
        return (None, "Google Books", 0)

def buscar_gutenberg(consulta):
    """📕 4. Project Gutenberg LIBROS GRATIS EN ESPAÑOL"""
    actualizar_contador()
    try:
        url = f"https://gutendex.com/books/?search={consulta}&languages=es"
        r = requests.get(url, headers=CABECERAS_ES, timeout=8)
        if r.status_code != 200: return (None, "Gutenberg", 0)
        libros = r.json().get("results", [])[:2]
        if not libros: return (None, "Gutenberg", 0)
        lineas = [f"Existen libros gratuitos sobre el tema:"]
        for lib in libros:
            aut = lib.get("authors", [{}])[0].get("name", "Anónimo")
            lineas.append(f"• '{lib.get('title','?')}' de {aut}")
        return ("\n".join(lineas), "Project Gutenberg", 2)
    except:
        return (None, "Gutenberg", 0)

def buscar_hathitrust(consulta):
    """📚 5. HathiTrust Biblioteca Digital"""
    actualizar_contador()
    try:
        url = f"https://catalog.hathitrust.org/api/volumes/simple/json/title/{consulta}"
        r = requests.get(url, headers=CABECERAS_ES, timeout=10)
        if r.status_code != 200: return (None, "HathiTrust", 0)
        recs = list(r.json().get("records", {}).values())[:2]
        if not recs: return (None, "HathiTrust", 0)
        lineas = ["En bibliotecas digitales se encuentra:"]
        for rec in recs:
            tit = rec.get("titles", ["?"])[0]
            aut = rec.get("authors", ["Autor desconocido"])[0]
            anio = rec.get("publishDates", ["?"])[0]
            lineas.append(f"• {tit} ({anio}), {aut}")
        return ("\n".join(lineas), "HathiTrust", 2)
    except:
        return (None, "HathiTrust", 0)

def buscar_internet_archive(consulta):
    """📦 6. Internet Archive Archivo Digital Mundial"""
    actualizar_contador()
    try:
        url = f"https://archive.org/advancedsearch.php?q={consulta}&fl[]=title,fl[]=description,fl[]=year&sort[]=downloads desc&rows=2&output=json"
        r = requests.get(url, headers=CABECERAS_ES, timeout=10)
        if r.status_code != 200: return (None, "Internet Archive", 0)
        docs = r.json().get("response", {}).get("docs", [])
        if not docs: return (None, "Internet Archive", 0)
        lineas = ["En archivos digitales históricos:"]
        for d in docs[:2]:
            desc = d.get("description", "")
            desc = desc[0][:200] if isinstance(desc, list) else desc[:200]
            lineas.append(f"• {d.get('title','?')} ({d.get('year','s/f')}): {desc}")
        return ("\n".join(lineas), "Internet Archive", 2)
    except:
        return (None, "Internet Archive", 0)

def buscar_loc(consulta):
    """🏛️ 7. Library of Congress Catálogo Internacional"""
    actualizar_contador()
    try:
        url = f"https://www.loc.gov/search/?q={consulta}&fo=json&c=100&at=results"
        r = requests.get(url, headers=CABECERAS_ES, timeout=10)
        if r.status_code != 200: return (None, "Library of Congress", 0)
        res = r.json().get("results", [])[:2]
        if not res: return (None, "Library of Congress", 0)
        lineas = ["Registros en el catálogo de la Biblioteca del Congreso:"]
        for item in res:
            desc = item.get("description", [""])[0][:180] if item.get("description") else ""
            lineas.append(f"• {item.get('title','?')} [{item.get('date','?')}]: {desc}")
        return ("\n".join(lineas), "Library of Congress", 1)
    except:
        return (None, "Library of Congress", 0)

# ─══════════════════════════════════════════════════════════════─
# 🧠 SISTEMA INTELIGENTE: PUNTUAR → ELEGIR MEJOR → RESUMIR
# ─══════════════════════════════════════════════════════════════─
def puntuar_respuesta(texto, fuente, base, consulta):
    """Asigna puntuación FINAL a cada resultado para elegir al GANADOR"""
    puntos = base
    l = len(texto)
    # Longitud ideal = entre 300 y 800 caracteres
    if 300 <= l <= 800: puntos += 4
    elif 200 <= l < 300: puntos += 2
    elif l > 800: puntos += 3  # Largo pero bueno
    else: puntos -= 2  # Muy corto = poco útil
    
    # ¿Contiene la palabra clave? = es RELEVANTE
    c_sin = quitar_tildes(consulta).lower()
    t_sin = quitar_tildes(texto).lower()
    if c_sin in t_sin: puntos += 3
    elif any(p in t_sin for p in c_sin.split()): puntos += 1
    
    # Penaliza texto roto, HTML o caracteres raros
    if re.search(r"<[^>]+>", texto): puntos -= 3
    if texto.count("�") > 0 or texto.count("  ") > 5: puntos -= 2
    
    return max(puntos, 0)  # Nunca menor a 0

def resumir_levemente(texto):
    """Corta el texto de forma NATURAL: en un PUNTO FINAL, ~550 caracteres"""
    texto = re.sub(r"\s+", " ", texto).strip()
    if len(texto) <= 600:
        return texto  # Ya es tamaño perfecto
    
    # Cortamos objetivo ~550, luego buscamos el PUNTO FINAL más cercano hacia atrás
    objetivo = 550
    corte = objetivo
    # Buscar último '. ' antes del objetivo
    ultimo_punto = texto.rfind(". ", 200, objetivo)
    if ultimo_punto > 200:
        corte = ultimo_punto + 1  # Incluir el punto
    else:
        # Si no hay punto, buscar espacio
        ultimo_espacio = texto.rfind(" ", 200, objetivo)
        corte = ultimo_espacio if ultimo_espacio > 200 else objetivo
    
    resumen = texto[:corte].strip()
    if not resumen.endswith("."):
        resumen += "..."
    return resumen

def elegir_mejor_respuesta(todos_los_resultados, consulta):
    """
    RECIBE: lista de (texto, fuente, puntaje_base)
    HACE: puntúa todos → elige GANADOR → resume → agrega extras
    DEVUELVE: respuesta final lista para mostrar al usuario
    """
    # Paso 1: Quitar vacíos y puntuar TODOS
    puntuados = []
    for texto, fuente, base in todos_los_resultados:
        if not texto or len(texto.strip()) < 40:
            continue
        pts = puntuar_respuesta(texto, fuente, base, consulta)
        puntuados.append((pts, fuente, texto))
    
    if not puntuados:
        return (
            f"😅 No encontré información clara y fiable sobre '{consulta}' en ninguna de mis fuentes.\n"
            f"💡 Intenta cambiar las palabras, ser más específico o revisar la escritura."
        )
    
    # Paso 2: Ordenar de MAYOR a MENOR puntuación
    puntuados.sort(reverse=True, key=lambda x: x[0])
    pts_ganador, fuente_ganadora, texto_ganador = puntuados[0]
    
    # Paso 3: Resumir levemente al GANADOR
    resumen_principal = resumir_levemente(texto_ganador)
    
    # Paso 4: Construir respuesta FINAL BONITA Y CLARA
    respuesta = f"🤖 METEORY IA — Respuesta sobre: **{consulta.upper()}**\n"
    respuesta += f"📌 Fuente principal elegida: {fuente_ganadora} (puntuación: {pts_ganador}/10)\n"
    respuesta += "─" * 55 + "\n\n"
    respuesta += f"📝 {resumen_principal}\n\n"
    
    # Paso 5: Si hay otras fuentes buenas (puntuación > 3), agregar como DATOS EXTRA
    extras = [p for p in puntuados[1:] if p[0] >= 3 and p[1] != fuente_ganadora][:2]
    if extras:
        respuesta += "📌 INFORMACIÓN ADICIONAL DE OTRAS FUENTES:\n"
        for pts, fte, txt in extras:
            respuesta += f"\n• 🔹 {fte}:\n  {resumir_levemente(txt)[:250]}\n"
    
    # Pie
    respuesta += "\n" + ("═" * 55) + "\n"
    respuesta += (
        f"✅ Respuesta seleccionada automáticamente como la más clara y fiable.\n"
        f"💾 Guardada en mi base de datos para responder más rápido la próxima vez."
    )
    return respuesta

# ─══════════════════════════════════════════════════════════════─
# 🔍 FUNCIÓN MAESTRA DE BÚSQUEDA
# ─══════════════════════════════════════════════════════════════─
def buscar_informacion(pregunta_original):
    consulta = limpiar_pregunta(pregunta_original)
    if not consulta:
        return "🤔 No escribiste nada. Por favor introduce una pregunta válida 😊"
    
    reiniciar_contador()
    
    # ORDEN DE LAS 7 FUENTES (prioridad de mejor a peor para definiciones)
    buscadores = [
        buscar_wikipedia,
        buscar_duckduckgo,
        buscar_google_books,
        buscar_gutenberg,
        buscar_hathitrust,
        buscar_internet_archive,
        buscar_loc,
    ]
    
    # Ejecuta TODOS y recolecta
    resultados = []
    for funcion in buscadores:
        try:
            res = funcion(consulta)
            resultados.append(res)
        except:
            actualizar_contador()
            continue
    
    finalizar_contador()  # Borra la línea del contador
    time.sleep(0.15)      # Pequeña pausa visual
    
    # El sistema inteligente elige, resume y formatea
    return elegir_mejor_respuesta(resultados, consulta)

# ─══════════════════════════════════════════════════════════════─
# ⚙️ FLUJO PRINCIPAL DE RESPUESTA (ORDEN ESTRICTO INQUEBRANTABLE)
# ─══════════════════════════════════════════════════════════════─
def obtener_respuesta(mensaje):
    mensaje_clave = mensaje.lower().strip()
    
    # 0. Vacío
    if not mensaje_clave:
        return "🤔 Por favor escribe una pregunta 😊"
    
    datos = cargar_base()

    # ⚡ PASO 1: BASE DE DATOS PRIMERO (SIEMPRE)
    if mensaje_clave in datos:
        guardada = datos[mensaje_clave]
        if not es_respuesta_mala(guardada):
            return "⚡ Respuesta rápida desde mi base de datos 🧠\n\n" + guardada
        # Si era mala, continúa a buscar de nuevo

    # 💬 PASO 2: COSAS PROPIAS DE LA IA → NUNCA BUSCA INTERNET
    tipo = es_respuesta_propia(mensaje)
    if tipo == "saludos":
        return random.choice(respuestas_propias["saludos"])
    if tipo in respuestas_propias:
        return respuestas_propias[tipo]

    # 🔍 PASO 3: BUSCA → ELIGE MEJOR → RESUME → GUARDA
    respuesta_final = buscar_informacion(mensaje)
    guardar_en_base(mensaje, respuesta_final)
    return respuesta_final

# ─══════════════════════════════════════════════════════════════─
# 🚀 ARRANQUE DEL PROGRAMA
# ─══════════════════════════════════════════════════════════════─
if __name__ == "__main__":
    os.system("clear")
    print("╔" + "═"*60 + "╗")
    print("║       🤖   METEORY  IA  —  VERSIÓN  FINAL  100%   🤖       ║")
    print("╚" + "═"*60 + "╝")
    iniciar_sistema()
    print("\n✅ CARACTERÍSTICAS ACTIVAS:")
    print("   • Todo en ESPAÑOL | Tono normal + emojis 😊")
    print("   • 1° → Base de datos 🧠 | 2° → Respuestas propias 💬")
    print("   • 3° → Busca en 7 fuentes 🌐 → ELIGE LA MEJOR ✅")
    print("   • Respuesta levemente resumida, clara para humanos 📝")
    print("   • Contador animado (sin mensajes internos) ⏳")
    print("   • 2 carpetas separadas: código ↔ base_de_datos 📂")
    print("\n🌐 FUENTES: Wikipedia ES · DuckDuckGo ES · Google Books ·")
    print("   Gutenberg · HathiTrust · Internet Archive · Library of Congress")
    print("\n💡 Escribe 'chao', 'adiós' o 'salir' para terminar")
    print("─"*62)

    while True:
        try:
            pregunta = input("\n🙋 Tú: ")
        except (EOFError, KeyboardInterrupt):
            print("\n\n👋 Saliendo de Meteory IA... ¡Hasta luego!")
            break
        
        if pregunta.lower().strip() in ["salir", "exit", "adios", "adiós", "chao", "chau"]:
            print("🤖 Meteory: Hasta luego 👋. ¡Vuelve pronto!")
            break
        
        resp = obtener_respuesta(pregunta)
        print("\n" + "─"*62)
        print(f"\n{resp}")
        print("\n" + "═"*62)

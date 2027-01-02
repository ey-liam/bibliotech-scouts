"""Prueba E2E reproducible (local y GitHub Actions CI) para BiblioTech Scout."""
import functools
import http.server
import re
import socketserver
import sys
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
EMOJI_RE = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\u2728\u2705\u274C\u2764\u23F0-\u23FF\u200D\uFE0F]")


def start_server(port: int = 18775):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def dismiss_consent(page):
    try:
        is_direct = page.evaluate(
            "() => { const sp = new URLSearchParams(location.search); const h = (location.hash||'').replace(/^#/, '').toLowerCase(); return Boolean(sp.get('q') || sp.get('doc') || sp.get('vista') || sp.get('seccion') || sp.get('autofill') || (h && !['inicio','buscador','seccion-buscador'].includes(h))); }"
        )
        if not is_direct and page.evaluate("localStorage.getItem('bt_welcome_seen_v1') !== '1'"):
            page.wait_for_selector("#welcomeModal:not(.hidden)", timeout=4000)
            page.wait_for_timeout(140)
    except Exception:
        pass
    if page.locator("#welcomeModal:not(.hidden)").count() > 0:
        page.locator("#startWelcomeModalBtn").click(timeout=5000)
        page.locator("#welcomeModal").wait_for(state="hidden", timeout=3000)
    try:
        if page.evaluate("localStorage.getItem('bt_cookie_consent_v1') !== 'accepted'"):
            page.wait_for_selector("#cookieConsentBanner:not(.hidden)", timeout=1500)
        btn = page.locator("#consentAcceptBtn")
        if btn.is_visible():
            btn.click()
            page.locator("#cookieConsentBanner").wait_for(state="hidden", timeout=2000)
    except Exception:
        pass
    try:
        page.evaluate("document.querySelectorAll('.bt-web-toast').forEach(el => el.remove())")
    except Exception:
        pass


def run_e2e(test_webkit: bool = False):
    server = start_server(18775)
    errors = []
    telemetry_reqs = []
    simulating_offline = {"active": False}

    def on_pageerror(err):
        msg = str(err)
        if simulating_offline["active"] and "Failed to fetch" in msg:
            return
        errors.append(f"pageerror: {err}")

    def on_console(msg):
        if msg.type != "error":
            return
        txt = msg.text
        if simulating_offline["active"] and ("ERR_INTERNET_DISCONNECTED" in txt or "Failed to fetch" in txt):
            return
        errors.append(f"console.{msg.type}: {txt}")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1366, "height": 860})

            def trap_telemetry(route):
                telemetry_reqs.append(route.request.url)
                route.abort()

            ctx.route("**/formsubmit.co/**", trap_telemetry)
            ctx.route("**/workers.dev/**", trap_telemetry)
            ctx.route("**/docs.google.com/**", lambda route: route.fulfill(status=200, content_type="text/html", body="<html><body>Mock PDF Viewer</body></html>"))
            page = ctx.new_page()
            page.on("pageerror", on_pageerror)
            page.on("console", on_console)

            page.goto("http://127.0.0.1:18775/", wait_until="networkidle")

            # Verificar que el modal de bienvenida en 3 páginas + QR aparece en la primera visita
            page.wait_for_selector("#welcomeModal:not(.hidden)", timeout=4000)
            assert "Página 1 de 3" in page.locator("#welcomePageIndicator").inner_text(), "Bienvenida no inició en página 1 de 3"
            page.click("#nextWelcomePageBtn")
            assert "Página 2 de 3" in page.locator("#welcomePageIndicator").inner_text(), "Bienvenida no avanzó a página 2 de 3"
            page.click("#nextWelcomePageBtn")
            assert "Página 3 de 3" in page.locator("#welcomePageIndicator").inner_text(), "Bienvenida no avanzó a página 3 de 3"
            qr_loaded = page.evaluate(
                "() => { const img = document.querySelector('#welcomeModal img[src*=\"qr-bibliotech.png\"]'); return Boolean(img && img.complete && img.naturalWidth > 100); }"
            )
            assert qr_loaded, "El código QR de bienvenida no cargó correctamente"
            dismiss_consent(page)
            assert page.evaluate("localStorage.getItem('bt_welcome_seen_v1') === '1'"), "No se guardó bt_welcome_seen_v1"

            # Verificar que al recargar YA NO aparece automáticamente
            page.reload(wait_until="networkidle")
            assert page.locator("#welcomeModal").evaluate("el => el.classList.contains('hidden')"), "El modal de bienvenida volvió a salir tras recargar"

            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Desktop horizontal overflow"

            # Verificar v9.1.0: Espacios dedicados (inicio activo por defecto), cero emojis visibles,
            # botón único Preguntas al azar con clase btn-shuffle-questions, menú ¿Qué es BiblioTech?, banner y Lector compacto
            assert page.evaluate("document.documentElement.getAttribute('data-bt-active-view') === 'inicio'"), "Vista inicial no es inicio"
            assert page.locator("#btWorkspaceHub").is_visible(), "Hub de espacios en Inicio no visible"
            assert not page.locator("#foro").is_visible(), "La Fogata no debe mostrarse en la vista Inicio"

            body_text = page.evaluate("document.body.innerText")
            bad_emojis = [ch for ch in EMOJI_RE.findall(body_text) if ch not in ("✓", "✕", "✔", "→", "←", "↗", "–", "—", "•", "·")]
            assert not bad_emojis, f"Se encontraron emojis visibles en el DOM: {set(bad_emojis)}"

            assert page.locator("#shuffleQuestionsBtn").count() == 0, "Sigue existiendo el segundo botón #shuffleQuestionsBtn"
            rand_btn = page.locator("#randomPoolBtn")
            assert "Preguntas al azar" in rand_btn.inner_text(), "Texto incorrecto en #randomPoolBtn"
            assert rand_btn.evaluate("el => el.classList.contains('btn-shuffle-questions')"), "#randomPoolBtn no usa el estilo .btn-shuffle-questions"
            rand_btn.click()
            page.wait_for_timeout(350)

            assert (page.locator('#navegacion-principal a[href="#acerca"]').text_content() or "").strip() == "¿Qué es BiblioTech?", "Enlace menú ¿Qué es BiblioTech? incorrecto"
            assert (page.locator("#acerca .section-eyebrow").text_content() or "").strip() == "Proyecto sin fines de lucro", "Eyebrow #acerca incorrecto"

            # Probar banner superior de actualización disponible
            page.evaluate("window.__btShowUpdateBanner('Prueba E2E de actualización 9.1.0')")
            assert not page.locator("#updateAvailableBanner").evaluate("el => el.classList.contains('hidden')"), "Banner de actualización no se mostró"
            page.click("#btnDismissAppUpdate")
            assert page.locator("#updateAvailableBanner").evaluate("el => el.classList.contains('hidden')"), "Banner de actualización no se cerró"

            # Probar búsqueda en Inicio
            page.fill("#askInput", "SMART")
            page.click("#askSubmitBtn")
            page.wait_for_selector("#answerContainer:not(.hidden)", timeout=15000)
            ans_text = page.locator("#answerBody").inner_text()
            assert len(ans_text.strip()) > 30, "Respuesta vacía en buscador"

            # Probar pregunta con topic_id y pregunta sobre BiblioTech
            page.fill("#askInput", "¿Qué es BiblioTech Scout y quién la creó?")
            page.click("#askSubmitBtn")
            page.wait_for_timeout(250)
            ans_bt = page.locator("#answerBody").inner_text()
            assert "Liam Durán" in ans_bt, "Respuesta sobre BiblioTech no incluyó autor"

            # Probar búsqueda de FAES y Convocatoria Intercultural Challenge 2026
            page.fill("#askInput", "Intercultural Challenge 2026")
            page.click("#askSubmitBtn")
            page.wait_for_timeout(300)
            ans_ic = page.locator("#answerBody").inner_text()
            assert "17 de octubre" in ans_ic or "Embajador" in ans_ic, "Respuesta Intercultural Challenge 2026 incompleta"

            # Probar v10.0.0: código anónimo BT-XXXXXX, respuestas específicas de Aventura/FES/Go Solar y espacio 4 Ejes PJOS
            dev_uid = page.evaluate("window.__btGetDeviceUid && window.__btGetDeviceUid()")
            assert dev_uid and re.match(r"^BT-[A-Z0-9]{6,10}$", dev_uid), f"Código de dispositivo inválido: {dev_uid}"

            page.fill("#askInput", "¿Qué es «Aventura Agua (Protección y cuidado)» en Clan de Rovers y cómo se acredita?")
            page.click("#askSubmitBtn")
            page.wait_for_timeout(350)
            ans_agua = page.locator("#answerBody").inner_text()
            assert "Carnet Aventuras en la Naturaleza" in ans_agua and "cuarta competencia" in ans_agua, f"Aventura Agua devolvió respuesta inesperada: {ans_agua[:160]}"

            page.fill("#askInput", "¿Qué es y para qué sirve «Especialidad Scout (Comunidad): Cocina en campamento»?")
            page.click("#askSubmitBtn")
            page.wait_for_timeout(350)
            ans_fes = page.locator("#answerBody").inner_text()
            assert "Conozco" in ans_fes and "Aplico" in ans_fes and "Texto16" not in ans_fes, f"Especialidad FES no mostró fases reales limpias: {ans_fes[:180]}"

            page.fill("#askInput", "Go Solar")
            page.click("#askSubmitBtn")
            page.wait_for_timeout(300)
            ans_solar = page.locator("#answerBody").inner_text()
            assert "Scouts Go Solar" in ans_solar and "P8.7" in ans_solar, "Go Solar no mostró P8.7"

            # Verificar v11.3.0: barra superior con 8 espacios, identidad BiblioTech Scout by Liam, cintillo diagonal y logo ADC
            nav_items = page.evaluate(
                "() => Array.from(document.querySelectorAll('.desktop-quick-nav a')).map(el => el.innerText.trim())"
            )
            expected_nav = ["Inicio", "Guía", "Biblioteca", "Ejes Temáticos", "Skills", "Editor de archivos", "Agentes de Cambio", "La Fogata"]
            assert nav_items == expected_nav, f"Barra superior v11.1.0 inesperada: {nav_items}"
            hero_title_txt = page.locator(".hero-title").inner_text()
            assert "bibliotech scout" in hero_title_txt.lower() and "by liam" in hero_title_txt.lower(), f"Falta 'BiblioTech Scout by Liam' en Hero: {hero_title_txt}"
            inicio_lower = (page.locator("#inicio").inner_text() + " " + page.locator("#buscador").inner_text()).lower()
            assert "respuestas verificadas" not in inicio_lower and "descargadas sin conexión" not in inicio_lower, "Quedó texto obvio en portada o buscador"
            assert page.locator("#btWorkspaceHub .bt-tools-diagonal-badge").is_visible(), "Falta cintillo diagonal en #btWorkspaceHub"
            assert page.locator("#btWorkspaceHub .bt-ws-adc-ribbon img").is_visible(), "Falta imagen oficial de Agentes de Cambio en Hub"
            assert page.evaluate("() => { const im = document.querySelector('#btWorkspaceHub .bt-ws-adc-ribbon img'); return Boolean(im && im.complete && im.naturalWidth > 0); }"), "Logo ADC en Hub no cargó"

            # Verificar v11.4.0: listón insignia diagonal en cabecera y orbes de fondo animados en Estándar / estáticos en Lite
            brand_clip = page.locator(".brand-logo").evaluate("el => getComputedStyle(el).clipPath")
            assert "polygon" in str(brand_clip), f"Falta clip-path diagonal en .brand-logo: {brand_clip}"
            assert page.locator(".bt-ambient-bg .bt-ambient-orb").count() == 3, "Faltan 3 orbes en .bt-ambient-bg"
            prev_perf = page.evaluate("document.documentElement.getAttribute('data-bt-perf') || 'standard'")
            page.evaluate("document.documentElement.setAttribute('data-bt-perf', 'standard')")
            std_orb = page.evaluate("() => { const s = getComputedStyle(document.querySelector('.bt-ambient-bg .bt-ambient-orb.is-purple')); return { display: s.display, anim: s.animationName }; }")
            assert std_orb["display"] != "none" and std_orb["anim"] != "none", f"El degradado ambiental debe animarse en Modo Estándar: {std_orb}"
            page.evaluate("document.documentElement.setAttribute('data-bt-perf', 'lite')")
            lite_orb = page.evaluate("() => { const s = getComputedStyle(document.querySelector('.bt-ambient-bg .bt-ambient-orb.is-purple')); return { display: s.display, anim: s.animationName }; }")
            assert lite_orb["display"] != "none" and lite_orb["anim"] == "none", f"El degradado ambiental debe quedar visible y estático en Modo Lite: {lite_orb}"
            page.evaluate("(v) => document.documentElement.setAttribute('data-bt-perf', v)", prev_perf)

            # Verificar v11.5.0: controles del Buscador integrados en .search-hub-head y funcionando
            assert page.locator(".search-hub-head #toggleAskSectionBtn").is_visible(), "#toggleAskSectionBtn debe vivir en .search-hub-head"
            assert page.locator(".search-hub-head #randomPoolBtn").is_visible(), "#randomPoolBtn debe vivir en .search-hub-head"
            page.click("#toggleAskSectionBtn")
            assert page.locator("#askSectionDrawer").is_visible(), "#askSectionDrawer no abrió desde .search-hub-head"
            page.click("#toggleAskSectionBtn")

            # Navegar al espacio independiente Ejes Temáticos (#ejes-pjos) y medir rapidez de cambio
            guia_ms = page.evaluate(
                "() => { const t0 = performance.now(); window.__btSwitchView('guia'); return performance.now() - t0; }"
            )
            assert guia_ms < 50, f"Cambio de vista hacia Guía tardó demasiado: {guia_ms:.1f} ms"
            page.click('.desktop-quick-nav [data-bt-go-view="ejes"]')
            assert page.locator("#ejes-pjos").is_visible(), "Espacio #ejes-pjos no visible"
            assert page.locator("#ejes-pjos [data-bt-jump-skill], #ejes-pjos [data-ejes-filter-lib], #ejes-pjos [data-ejes-open-tpl]").count() == 0, "Quedaron botones de salto cruzado en #ejes-pjos"
            assert "Salud y Bienestar" in page.locator("#btAxisDetailPanel").inner_text(), "Detalle inicial de Salud no visible"

            # Validar colores correctos de cada eje al seleccionarlo (Salud=azul/cian, Habilidades=naranja, Ambiente=verde, Paz=rosa)
            def axis_border_rgb(axis_key):
                page.click(f'[data-axis-pick="{axis_key}"]')
                page.wait_for_timeout(260)
                return page.evaluate(
                    """(k) => {
                      const st = getComputedStyle(document.querySelector(`.bt-axis-card.is-${k}.is-active`));
                      const m = st.borderTopColor.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)/);
                      return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : [0,0,0];
                    }""",
                    axis_key,
                )

            rgb_salud = axis_border_rgb("salud")
            assert rgb_salud[2] > rgb_salud[0], f"Salud debe ser azul/cian, salió {rgb_salud}"
            rgb_hab = axis_border_rgb("habilidades")
            assert rgb_hab[0] > rgb_hab[2], f"Habilidades debe ser naranja, salió {rgb_hab}"
            rgb_amb = axis_border_rgb("ambiente")
            assert rgb_amb[1] > rgb_amb[0] and rgb_amb[1] > rgb_amb[2], f"Ambiente debe ser verde, salió {rgb_amb}"
            rgb_paz = axis_border_rgb("paz")
            assert rgb_paz[0] > rgb_paz[1] and rgb_paz[2] > rgb_paz[1], f"Paz debe ser rosa/magenta, salió {rgb_paz}"
            assert "Paz y Participación Comunitaria" in page.locator("#btAxisDetailPanel").inner_text(), "Cambio de eje a Paz falló"
            page.click('[data-axis-pick="ambiente"]')
            assert "Tribu de la Tierra" in page.locator("#btAxisDetailPanel").inner_text(), "Cambio de eje a Ambiente falló"
            assert page.locator("#btPickerResultsGrid .bt-picker-doc-card").count() >= 1, "Armador de actividades no sugirió fichas"
            page.click("#btSuggestAxisDocsBtn")
            assert page.locator("#btPickerResultsGrid .bt-picker-doc-card").count() >= 1, "Recarga de fichas por eje falló"

            # Laboratorio 1 (cajón desplegable): Salud (Escudo A Salvo + Semáforo Salida Segura)
            page.click("#btLabSaludDetails > summary")
            page.click('[data-sfh-step="comunicar"]')
            assert "CONECTA" in page.locator("#btSfhStepDetail").inner_text(), "Paso Comunicar de A Salvo no actualizó"
            page.locator('#btSafeTripChecklist [data-safe-trip-chk="jl304"]').check()
            assert "1 / 8" in page.locator("#btSafeTripBadge").inner_text(), "Semáforo de salida segura no sumó check"

            # Laboratorio 2 (cajón desplegable): Ambiente (Impacto Cero Papel + Misión Planeta sin salto cruzado)
            page.click("#btLabAmbienteDetails > summary")
            sheets_before = int(page.locator("#btEcoTotalSheets").inner_text().strip() or "0")
            page.click("#btEcoAddPaperlessSessionBtn")
            sheets_after = int(page.locator("#btEcoTotalSheets").inner_text().strip() or "0")
            assert sheets_after >= sheets_before + 5, "Contador Cero Papel no incrementó +5 hojas"
            page.click('[data-eco-mission="plasticos"]')
            assert "Plastic Tide Turners" in page.locator("#btEcoMissionBody").inner_text(), "Misión Cero Plásticos no cargó"

            # Laboratorio 3 (cajón desplegable): Paz (Bitácora Mensajeros de la Paz con copia local sin salir de la sección)
            page.click("#btLabPazDetails > summary")
            page.fill("#btMopProjectInput", "Colecta Invernal Patrulla E2E")
            page.fill("#btMopHoursInput", "12")
            page.click('#btMopLogForm button[type="submit"]')
            assert "12 h" in page.locator("#btMopTotalHoursBadge").inner_text(), "Bitácora MoP no registró 12 horas"
            page.click("#btMopCopySummaryBtn")

            # Laboratorio 4 (cajón desplegable): Habilidades (Constructor Guiado SMART con copia local y píldoras ODS estilizadas)
            page.click("#btLabSmartDetails > summary")
            first_ods = page.locator("#btLabSmartDetails .bt-smart-ods-pill").first
            ods_inactive_bg = first_ods.evaluate("el => getComputedStyle(el).backgroundColor")
            first_ods.click()
            assert first_ods.evaluate("el => el.classList.contains('is-active')"), "Click en .bt-smart-ods-pill no activó .is-active"
            ods_style = first_ods.evaluate(
                "el => { const s = getComputedStyle(el); return { cur: s.cursor, bs: s.borderTopStyle, bg: s.backgroundColor, bi: s.backgroundImage }; }"
            )
            assert ods_style["cur"] == "pointer" and ods_style["bs"] != "outset" and ods_style["bg"] != "rgb(240, 240, 240)", f".bt-smart-ods-pill sin estilo correcto: {ods_style}"
            assert ods_style["bg"] != ods_inactive_bg or (ods_style["bi"] and ods_style["bi"] != "none"), f".bt-smart-ods-pill.is-active no cambió apariencia: {ods_style}"
            page.click('[data-smart-example="s"]')
            page.click('[data-smart-example="m"]')
            page.click('[data-smart-example="a"]')
            page.click('[data-smart-example="r"]')
            page.click('[data-smart-example="t"]')
            assert "5 / 5 bloques SMART" in page.locator("#btSmartScoreBadge").inner_text(), "Constructor SMART no marcó 5/5"
            ejes_text = page.locator("#ejes-pjos").inner_text()
            bad_ejes_emojis = [ch for ch in EMOJI_RE.findall(ejes_text) if ch not in ("✓", "✕", "✔", "→", "←", "↗", "–", "—", "•", "·")]
            assert not bad_ejes_emojis, f"Emojis detectados en #ejes-pjos: {set(bad_ejes_emojis)}"
            page.click("#btSmartCopyTextBtn")
            assert page.locator("#btSmartTransferBtn").count() == 0, "#btSmartTransferBtn debe estar eliminado"

            # Verificar filtro por Eje Temático en Biblioteca (abriendo el cajón de filtros)
            page.click('.desktop-quick-nav [data-bt-go-view="biblioteca"]')
            page.click("#btLibFiltersDisclosure > summary")
            page.select_option("#libraryAxisFilter", "ambiente")
            assert page.locator("#libraryBookshelfGrid .book-card").count() >= 1, "Filtro #libraryAxisFilter=ambiente quedó vacío"
            page.click("#resetLibraryFiltersBtn")

            # Navegar al espacio Biblioteca y Catálogo unificados, verificar 12 archivos por defecto y carga progresiva (+12)
            page.click('.desktop-quick-nav [data-bt-go-view="biblioteca"]')
            assert page.locator("#btLibraryModeBar").is_visible(), "Barra de modos de Biblioteca no visible"
            assert page.locator("#biblioteca").is_visible(), "Estantes Visuales no visibles"
            assert not page.locator("#explorar").is_visible(), "Catálogo Avanzado debe iniciar oculto en modo Estantes"
            assert page.locator("#libraryBookshelfGrid .book-card").count() == 12, "Biblioteca debe mostrar 12 archivos por defecto"
            assert "Cargar más archivos" in page.locator("#libraryShowMoreBtn").inner_text(), "Botón Cargar más archivos no visible"
            page.click("#libraryShowMoreBtn")
            assert page.locator("#libraryBookshelfGrid .book-card").count() == 24, "Cargar más archivos no cargó +12 en Biblioteca"
            page.click('#libraryShelfTabs [data-shelf="faes"]')
            assert page.locator("#libraryBookshelfGrid .book-card").count() == 12, "Estante FAES debe mostrar 12 archivos inicialmente"
            page.click('#libraryShelfTabs [data-shelf="featured"]')
            page.click('#btLibraryModeBar [data-lib-mode="catalog"]')
            assert page.locator("#explorar").is_visible(), "Catálogo Avanzado no se mostró al cambiar pestaña"
            assert page.locator("#catalogGrid .doc-card").count() == 12, "Catálogo debe mostrar 12 archivos por defecto"
            page.click('#btLibraryModeBar [data-lib-mode="shelves"]')
            assert page.locator("#biblioteca").is_visible(), "Estantes Visuales no volvieron al cambiar pestaña"

            # Probar Lector compacto (#docModal): cajón Info oculto por defecto + Guardar + botón Reportar
            page.locator("#libraryBookshelfGrid .book-read-btn").first.click()
            page.wait_for_selector("#docModal:not(.hidden)", timeout=4000)
            assert page.locator("#modalDocInfoDrawer").evaluate("el => el.classList.contains('hidden')"), "Cajón Info debe iniciar oculto"
            page.click("#btnToggleDocInfo")
            assert not page.locator("#modalDocInfoDrawer").evaluate("el => el.classList.contains('hidden')"), "Cajón Info no se desplegó"
            # Comprobar que Ocultar/Mostrar preguntas relacionadas realmente oculta y vuelve a mostrar la lista
            page.wait_for_selector("#modalRelatedQuestionsBar:not(.hidden)", timeout=5000)
            assert page.locator("#modalRelatedQuestionsList").is_visible(), "Lista de preguntas relacionadas debe iniciar visible"
            page.click("#btnToggleModalRelated")
            assert not page.locator("#modalRelatedQuestionsList").is_visible(), "Botón Ocultar no ocultó #modalRelatedQuestionsList"
            assert page.locator("#btnToggleModalRelated").inner_text().strip() == "Mostrar", "Etiqueta de #btnToggleModalRelated no cambió a Mostrar"
            page.click("#btnToggleModalRelated")
            assert page.locator("#modalRelatedQuestionsList").is_visible(), "Botón Mostrar no volvió a mostrar #modalRelatedQuestionsList"
            page.click("#btnPinDoc")
            page.click("#btnReportDoc")
            page.wait_for_selector("#bugReportModal:not(.hidden)", timeout=4000)
            assert page.locator("#bugReportSection").input_value() == "Lector / Visor PDF o Excel", "No prellenó apartado Lector"
            page.click("#closeBugReportBtn")
            page.locator("#bugReportModal").wait_for(state="hidden", timeout=2000)
            page.click("#closeDocModalBtn")
            page.locator("#docModal").wait_for(state="hidden", timeout=2000)

            # Verificar acceso directo a Guardados en la barra superior de escritorio desde cualquier vista
            page.click('.desktop-quick-nav [data-bt-go-view="inicio"]')
            assert page.locator("#btnHeaderSaved").is_visible(), "Botón Guardados en barra superior desktop no visible"
            assert page.locator("#headerSavedCount").inner_text().strip() == "1", "Contador de guardados en cabecera desktop no actualizó"
            page.click("#btnHeaderSaved")
            page.wait_for_selector("#savedPanel:not(.hidden)", timeout=3000)
            assert page.locator("#savedPanelList .saved-card").count() == 1, "Panel de guardados no mostró el archivo guardado en escritorio"
            page.click("#savedPanel .saved-panel-close")
            page.locator("#savedPanel").wait_for(state="hidden", timeout=2000)

            # Probar modo oscuro
            page.keyboard.press("Escape")
            page.click("#btnToggleCampMode")
            assert page.evaluate("document.documentElement.getAttribute('data-camp-mode') === 'true'"), "Dark mode failed"

            # Navegar al espacio independiente Agentes de Cambio y a ¿Qué es BiblioTech? desde Menú
            page.click('.desktop-quick-nav [data-bt-go-view="agentes"]')
            assert page.locator("#agentes").is_visible(), "Apartado propio Agentes de Cambio no visible"
            adc_photo_h = page.locator("#agentes .adc-hero-photo").evaluate("el => el.getBoundingClientRect().height")
            assert 120 <= adc_photo_h <= 360, f"Proporción de fotografía hero en #agentes fuera de rango: {adc_photo_h}px"
            adc_eje_cols = page.evaluate("() => Array.from(document.querySelectorAll('#agentes .adc-eje-item')).map(el => getComputedStyle(el).borderTopColor)")
            assert len(adc_eje_cols) == 4 and len(set(adc_eje_cols)) == 4, f"Los 4 ejes en Agentes no muestran 4 colores distintos: {adc_eje_cols}"
            page.click("#navToggle")
            page.click('#navegacion-principal [data-bt-go-view="acerca"]')
            assert page.locator("#acerca").is_visible(), "Apartado propio ¿Qué es BiblioTech? no visible"

            # Navegar a Guía (Secciones, Temas frecuentes, Trámites y Vigencia documental bajo demanda)
            page.click('.desktop-quick-nav [data-bt-go-view="guia"]')
            page.click('#btGuideSubnav [data-guide-tab="secciones"]')
            assert page.locator("#secciones").is_visible(), "Apartado Secciones no visible en Guía"
            page.click('#btGuideSubnav [data-guide-tab="temas"]')
            assert page.locator("#guia-inicio").is_visible(), "Apartado Temas frecuentes no visible en Guía"
            first_acc = page.locator("#guia-inicio details.bt-acc-card").first
            assert first_acc.evaluate("el => el.hasAttribute('open')"), "Los acordeones de Guía deben venir desplegados por defecto"
            first_acc.locator("summary").click()
            assert not first_acc.evaluate("el => el.hasAttribute('open')"), "El acordeón no se contrajo al tocar su encabezado"
            first_acc.locator("summary").click()
            assert first_acc.evaluate("el => el.hasAttribute('open')"), "El acordeón no se volvió a desplegar"
            page.click('#btGuideSubnav [data-guide-tab="cambios"]')
            assert page.locator("#cambios").is_visible(), "Vigencia documental (#cambios) no visible al seleccionarla"
            page.click('#btGuideSubnav [data-guide-tab="secciones"]')

            # Navegar a Descarga y Modo Offline desde el Menú desplegable
            page.click("#navToggle")
            page.click('#navegacion-principal [data-bt-go-view="descarga"]')
            assert page.locator("#app").is_visible(), "Sección App / Offline no visible en vista Descarga"
            assert not page.locator("#guia-inicio").is_visible(), "Guía de Uso debe estar oculta en vista Descarga"

            # Probar descarga Modo Offline iOS / Web y verificación offline real
            assert page.locator("#btnHeaderDownload").is_visible(), "Botón descarga en cabecera no visible"
            page.click("#tabAppPwa")
            assert page.locator("#paneAppPwa").is_visible(), "Pestaña App Web no visible"
            assert page.locator("#btnInstallPwaDirect").is_visible(), "Botón Instalar App Web no visible"
            assert len(page.locator("#pwaStatusBadge").inner_text().strip()) > 3, "Estado App Web no inicializó"
            page.click("#tabAppIos")
            page.click("#btnDownloadWebOffline")
            page.wait_for_function(
                "() => document.getElementById('iosOfflineStatusBadge')?.classList.contains('ready')",
                timeout=35000,
            )
            badge_text = page.locator("#iosOfflineStatusBadge").inner_text()
            assert "Listo offline" in badge_text, f"Badge inesperado: {badge_text}"

            # Simular sin conexión
            try:
                page.wait_for_load_state("networkidle", timeout=3000)
            except Exception:
                pass
            simulating_offline["active"] = True
            ctx.set_offline(True)
            page.evaluate("window.dispatchEvent(new Event('offline'))")
            page.wait_for_timeout(150)
            assert not page.locator("#webOfflineNetBanner").evaluate("el => el.classList.contains('hidden')"), "Banner offline no visible"
            ctx.set_offline(False)
            page.evaluate("window.dispatchEvent(new Event('online'))")
            page.wait_for_timeout(200)
            simulating_offline["active"] = False

            # Probar menú desplegable -> Reportar error o bug -> formulario
            page.click("#navToggle")
            page.click("#openBugReportMenuBtn")
            page.wait_for_selector("#bugReportModal:not(.hidden)", timeout=4000)
            page.locator("#bugReportReasons .bt-bug-chip").first.click()
            assert page.locator("#bugReportReasons input[type='checkbox']").first.is_checked()
            page.fill("#bugReportDetails", "Prueba automatizada E2E de reporte")
            page.click("#submitBugReportBtn")
            page.wait_for_selector("#bugReportStatus.is-ok", state="attached", timeout=4000)
            page.locator("#bugReportModal").wait_for(state="hidden", timeout=6000)

            # Navegar al espacio Editor de archivos, comprobar orden superior del Workspace y probar Asistente + Bóveda
            page.click('.desktop-quick-nav [data-bt-go-view="formatos"]')
            assert page.locator("#editor-formatos").is_visible(), "Espacio Editor de archivos no visible"
            assert page.locator("#editorFormatosTitle").inner_text().strip() == "Editor de archivos", "Título de Editor de archivos incorrecto"
            assert "HERRAMIENTA ACTIVA" not in page.locator("#editor-formatos").inner_text(), "Leyenda HERRAMIENTA ACTIVA no se eliminó"
            ws_box = page.locator("#smartFormWorkspace").bounding_box()
            tpl_box = page.locator("#btTemplatesGridDetails").bounding_box()
            assert ws_box and tpl_box and ws_box["y"] < tpl_box["y"], f"#smartFormWorkspace debe ir arriba de #btTemplatesGridDetails ({ws_box} vs {tpl_box})"
            assert page.locator("#btnSfJumpCatalog").is_visible(), "Falta botón rápido #btnSfJumpCatalog en barra del Editor"
            page.click('#btEditorModeTabs [data-editor-tab="asistente"]')
            page.click('#btWizardSecPills [data-wiz-sec="tropa"]')
            page.click('#btWizardGoalPills [data-wiz-goal="insignia_final"]')
            wiz_btn_bad = page.evaluate(
                """() => Array.from(document.querySelectorAll('#btWizardResult .bt-wiz-action')).filter(el => {
                  const s = getComputedStyle(el);
                  return s.borderTopStyle === 'outset' || s.backgroundColor === 'rgb(240, 240, 240)' || s.cursor !== 'pointer';
                }).length"""
            )
            assert wiz_btn_bad == 0, f"Hay {wiz_btn_bad} botones .bt-wiz-action sin estilo en Asistente de trámites"
            page.click('#btEditorModeTabs [data-editor-tab="perfil"]')
            page.fill("#afName", "Liam Durán Prueba")
            page.fill("#afAge", "16")
            page.fill("#afGroup", "Grupo 53")
            page.fill("#afProvince", "Tláhuac-Xochimilco")
            page.click("#btnSaveAutofillProfile")
            assert "Perfil listo" in page.locator("#autofillStatusBadge").inner_text(), "No actualizó estado autofill"
            page.click("#btnPreviewAutofillDemo")
            page.wait_for_selector("#autofillDemoPreview:not(.hidden)", timeout=3000)
            assert "Liam Durán Prueba" in page.locator("#autofillDemoPreview").inner_text(), "Demo autofill sin datos"
            page.click('#btEditorModeTabs [data-editor-tab="editor"]')
            assert page.locator("#sfDocumentSheet .bt-sf-official-page").count() >= 1, "No se renderizó la página oficial de base en el Editor"
            page.wait_for_selector("#sfDocumentSheet canvas.bt-sf-preview-canvas", timeout=4000)
            canvas_ready = page.wait_for_function(
                "() => { const c = document.querySelector('#sfDocumentSheet canvas.bt-sf-preview-canvas'); return Boolean(c && c.width > 200 && c.height > 200); }",
                timeout=5000,
            )
            assert canvas_ready, "Canvas en vivo del Editor no pintó la hoja oficial"
            assert page.locator("#sfDocumentSheet .bt-sf-hitbox").count() >= 1, "Faltan áreas clicables interactivas sobre la vista previa"

            # Navegar al espacio independiente La Fogata (#foro) y probar flujo completo
            page.click('.desktop-quick-nav [data-bt-go-view="fogata"]')
            assert page.locator("#foro").is_visible(), "Espacio La Fogata no visible"
            assert page.locator("#forumStatsStrip .forum-stat-chip").count() >= 2, "Faltan chips en #forumStatsStrip"
            assert "La Fogata" in page.locator("#forumSectionTitle").inner_text(), "Título La Fogata incorrecto"
            assert "Todos" in page.locator('#forumChannelTabs [data-forum-channel="all"]').inner_text(), "Pestaña Todos faltante"
            page.click('#forumChannelTabs [data-forum-channel="adultos"]')
            adult_cards = page.locator("#forumPostsGrid .forum-post-card.is-adult").count()
            assert adult_cards >= 4, f"Faltan tarjetas adultos: {adult_cards}"
            page.click('#forumChannelTabs [data-forum-channel="jovenes"]')
            assert page.locator("#forumPostsGrid .forum-post-card:not(.is-adult)").count() >= 4, "Faltan tarjetas jóvenes"
            page.click("#btForumTagsDisclosure > summary")
            page.click('#forumTagBar [data-forum-tag="#meztitla"]')
            assert page.locator("#forumPostsGrid .forum-post-card").count() >= 1, "Filtro hashtag meztitla falló"
            tag_check = page.evaluate(
                """() => {
                  const active = document.querySelector('#forumTagBar .forum-tag-pill.active');
                  const idle = document.querySelector('#forumTagBar .forum-tag-pill:not(.active)');
                  if (!active || !idle) return { ok: false, reason: 'missing pill' };
                  const sa = getComputedStyle(active), si = getComputedStyle(idle);
                  return {
                    ok: sa.borderTopStyle !== 'outset' && si.borderTopStyle !== 'outset' && sa.cursor === 'pointer' && (sa.backgroundColor !== si.backgroundColor || sa.backgroundImage !== si.backgroundImage),
                    saBg: sa.backgroundColor,
                    saBi: sa.backgroundImage,
                    siBg: si.backgroundColor
                  };
                }"""
            )
            assert tag_check["ok"], f".forum-tag-pill.active sin contraste/estilo correcto: {tag_check}"
            page.click("#resetForumFiltersBtn")

            # Abrir compositor y comprobar validación de campos obligatorios (si quitamos el nombre real)
            page.click("#btnOpenForumComposer")
            page.wait_for_selector("#forumComposerModal:not(.hidden)", timeout=3000)
            assert page.locator("#forumPostRealName").input_value() == "Liam Durán Prueba", "Nombre real no autocompletado"
            page.fill("#forumPostRealName", "")
            page.fill("#forumPostTitle", "Botiquín compacto de Patrulla E2E")
            page.fill("#forumPostBody", "Llevar gasas estériles, cinta micropore y suero oral sobres en bolsa impermeable.")
            page.click("#submitForumPostBtn")
            page.wait_for_selector("#forumComposerStatus.is-error", timeout=2000)

            # Completar datos reales de seguridad pero elegir aparecer 100 % Anónimo en público
            page.fill("#forumPostRealName", "Nombre Privado E2E Secreto")
            page.fill("#forumPostGroup", "Grupo 53")
            page.fill("#forumPostProvince", "Tláhuac-Xochimilco")
            page.select_option("#forumPostVisibility", "anonymous")
            page.fill("#forumCustomTags", "#botiquin #e2e")
            page.click("#submitForumPostBtn")
            page.locator("#forumComposerModal").wait_for(state="hidden", timeout=3000)
            anon_card = page.locator('#forumPostsGrid .forum-post-card:has-text("Botiquín compacto de Patrulla E2E")')
            anon_text = anon_card.inner_text()
            assert "Scout Anónimo" in anon_text, "Modo anónimo no mostró Scout Anónimo"
            assert "Nombre Privado E2E Secreto" not in anon_text, "Nombre real se filtró en tarjeta anónima pública"
            outbox_has_secret = page.evaluate(
                "() => { const ob = JSON.parse(localStorage.getItem('bt_forum_outbox_v1') || '[]'); return ob.some(x => x.payload?.securityRecord?.realName === 'Nombre Privado E2E Secreto'); }"
            )
            assert outbox_has_secret, "Registro interno privado de seguridad no guardó el nombre real"

            # Editar publicación recién creada
            anon_card.locator("[data-edit-post]").click()
            page.wait_for_selector("#forumComposerModal:not(.hidden)", timeout=3000)
            page.fill("#forumPostTitle", "Botiquín compacto de Patrulla Editado E2E")
            page.click("#submitForumPostBtn")
            page.locator("#forumComposerModal").wait_for(state="hidden", timeout=3000)
            edited_card = page.locator('#forumPostsGrid .forum-post-card:has-text("Botiquín compacto de Patrulla Editado E2E")')
            assert "Editado" in edited_card.inner_text(), "Insignia Editado ausente"

            # Auditar botones visibles en La Fogata (.forum-like-btn, .forum-flag-btn, .forum-tag-chip)
            bad_forum_btns = page.evaluate(
                """() => Array.from(document.querySelectorAll('#foro .forum-like-btn, #foro .forum-flag-btn, #foro .forum-tag-chip')).filter(el => {
                  const r = el.getBoundingClientRect();
                  if (r.width === 0 || r.height === 0) return false;
                  const s = getComputedStyle(el);
                  return s.borderTopStyle === 'outset' || s.backgroundColor === 'rgb(240, 240, 240)' || s.cursor !== 'pointer';
                }).map(el => el.className)"""
            )
            assert not bad_forum_btns, f"Botones sin estilo detectados en La Fogata: {bad_forum_btns}"

            # Comentar y dar like en comentario y publicación
            edited_card.locator("[data-toggle-comments]").click()
            edited_card.locator(".forum-comment-form .forum-comment-input").fill("Buen consejo para campamentos largos.")
            edited_card.locator(".forum-comment-form .forum-comment-submit").click()
            edited_card.locator(".forum-comment-item [data-like-comment]").first.click()
            assert "Respuesta más útil" in edited_card.inner_text(), "Best comment badge no apareció"

            # Probar banderita de reporte en comentario exigiendo motivo
            edited_card.locator(".forum-comment-item [data-report-comment]").first.click()
            page.wait_for_selector("#bugReportModal:not(.hidden)", timeout=3000)
            assert page.locator("#forumModerationReasons").is_visible(), "Motivos de moderación no visibles"
            page.locator("#forumModerationReasons .bt-bug-chip").first.click()
            page.fill("#bugReportDetails", "Prueba E2E de reporte con explicación del motivo.")
            page.click("#submitBugReportBtn")
            page.wait_for_selector("#bugReportStatus.is-ok", state="attached", timeout=4000)
            page.locator("#bugReportModal").wait_for(state="hidden", timeout=6000)

            # Probar espacio interactivo Skills (#skills): 20 Claves, Nudos 3D, Tu Mochila, Pistas, Botiquín, Fogatas, Silbato y Reto
            page.click('.desktop-quick-nav [data-bt-go-view="skills"]')
            assert page.locator("#skills").is_visible(), "Espacio #skills no visible"
            skills_text = page.locator("#skills").inner_text()
            bad_skills_emojis = [ch for ch in EMOJI_RE.findall(skills_text) if ch not in ("✓", "✕", "✔", "→", "←", "↗", "–", "—", "•", "·", "↔")]
            assert not bad_skills_emojis, f"Emojis detectados en #skills: {set(bad_skills_emojis)}"
            assert page.locator("#btCipherOutputArea .bt-cipher-glyph-card svg").count() >= 5, "Semáforo SVG no se renderizó"
            page.click("#btSemaFlagStyleBtn")
            assert "Rojo/Amarillo" in page.locator("#btSemaFlagStyleBtn").inner_text(), "Toggle de banderines Semáforo falló"
            page.click("#btSemaFlagStyleBtn")

            page.click('#btCipherTypePills [data-cipher-kind="morse"]')
            assert "-" in page.locator("#btCipherOutputArea").inner_text() or "." in page.locator("#btCipherOutputArea").inner_text(), "Morse no tradujo"
            page.click('#btCipherTypePills [data-cipher-kind="murcielago"]')
            murc_out = page.locator("#btCipherOutputArea").inner_text()
            assert "450" in murc_out and "64" in murc_out, f"Murciélago SIEMPRE LISTOS inesperado: {murc_out}"

            page.fill("#btCipherTextInput", "MANADA SEEONEE")
            page.click('#btCipherTypePills [data-cipher-kind="badenpowell"]')
            assert "MOLOWO SEEALEE" in page.locator("#btCipherOutputArea").inner_text(), "Baden Powell falló"

            page.fill("#btCipherTextInput", "SCOUT")
            page.click('#btCipherTypePills [data-cipher-kind="agujerito"]')
            assert "SC938" in page.locator("#btCipherOutputArea").inner_text(), "Agujerito SCOUT falló"
            page.click('#btCipherTypePills [data-cipher-kind="alfabeto_rev"]')
            assert "HXLFG" in page.locator("#btCipherOutputArea").inner_text(), "Alfabeto al revés SCOUT falló"
            page.click('#btCipherTypePills [data-cipher-kind="alfabeto_med"]')
            assert "FPBHG" in page.locator("#btCipherOutputArea").inner_text(), "Alfabeto medio SCOUT falló"
            page.click('#btCipherTypePills [data-cipher-kind="palabra_clave"]')
            assert "QAMUS" in page.locator("#btCipherOutputArea").inner_text(), "Palabra clave CLARINET falló"
            page.click('#btCipherTypePills [data-cipher-kind="criptografo"]')
            assert "RBÑTS" in page.locator("#btCipherOutputArea").inner_text(), "Criptógrafo SCOUT falló"
            page.click('#btCipherTypePills [data-cipher-kind="brujula"]')
            assert "O5 S1 O4 E6 N6" in page.locator("#btCipherOutputArea").inner_text(), "Brújula SCOUT falló"
            page.click('#btCipherTypePills [data-cipher-kind="pigpen"]')
            assert page.locator("#btCipherMasterDiagram svg").count() >= 2, "Faltan diagramas maestros Pigpen (# y X)"
            page.click('#btCipherTypePills [data-cipher-kind="gato"]')
            assert page.locator("#btCipherMasterDiagram svg").count() == 1, "Falta cuadrícula Gato 3x3"
            page.click('#btCipherTypePills [data-cipher-kind="caracol"]')
            assert page.locator("#btCipherOutputArea .bt-spiral-cell.is-center").count() == 1, "Falta celda central de Caracol"

            page.click('#btSkillsTabs [data-skills-tab="nudos"]')
            assert page.locator("#skills [data-open-doc], #skills [data-bt-go-view]").count() == 0, "Quedaron botones de salto cruzado dentro de #skills"
            assert page.locator("#btKnotsGrid .bt-knot-card").count() >= 10, "Faltan nudos en #skills"
            page.wait_for_function("() => Array.from(document.querySelectorAll('#btKnotsGrid img.bt-knot-img')).length >= 10 && Array.from(document.querySelectorAll('#btKnotsGrid img.bt-knot-img')).every(img => img.complete && img.naturalWidth >= 400)", timeout=8000)
            page.locator('#btKnotsGrid [data-knot-step="rizo:1"]').click()
            assert page.locator('#btKnotsGrid [data-knot-step="rizo:1"]').evaluate("el => el.classList.contains('is-active')"), "Paso 2 de nudo no quedó activo"
            assert page.locator('#btKnotsGrid .bt-knot-card[data-knot-id="rizo"] .bt-knot-step-focus').get_attribute("data-step") == "1", "Indicador visual de paso en rizo no cambió a 1"
            page.locator('#btKnotsGrid [data-knot-zoom="rizo"]').click()
            page.wait_for_selector("#btKnotZoomModal:not(.hidden)", timeout=3000)
            assert page.locator("#btKnotZoomFocus").get_attribute("data-step") == "1", "Modal zoom de nudo no heredó paso activo"
            page.click('#btKnotZoomSteps [data-knot-zoom-step="rizo:2"]')
            assert page.locator("#btKnotZoomFocus").get_attribute("data-step") == "2", "Cambio de paso dentro de #btKnotZoomModal falló"
            page.click("#closeKnotZoomBtn")
            page.locator("#btKnotZoomModal").wait_for(state="hidden", timeout=3000)

            page.click('#btSkillsTabs [data-skills-tab="mochila"]')
            assert page.locator('#btPackZonePills [data-pack-zone-btn]').count() == 4, "Faltan botones de zona en Tu Mochila"
            page.click('#btPackZonePills [data-pack-zone-btn="cabezal"]')
            assert "1. Cabezal" in page.locator("#btPackZoneInfo").inner_text(), "Cambio de zona en Tu Mochila falló"
            page.fill("#btUserWeightKg", "60")
            assert "9.0 – 12.0 kg" in page.locator("#btPackMaxWeightLabel").inner_text(), "Cálculo de carga segura 60kg falló"
            camp_txt = page.locator("#btPackChecklist").inner_text()
            for expected_camp in ("Sleeping", "PVC (Plato, vaso y cuchara)", "Botella de agua (1L)", "Uniforme completo", "Equipo de bolsillo"):
                assert expected_camp in camp_txt, f"Falta '{expected_camp}' en Tu Mochila Campamento"
            page.click('#btPackClimatePills [data-pack-climate="lluvia"]')
            rain_txt = page.locator("#btPackChecklist").inner_text()
            assert "Chamarra o impermeable" in rain_txt and "Funda impermeable" not in rain_txt and "calcetines en bolsa" not in rain_txt, f"Regla de lluvia incorrecta: {rain_txt}"
            page.click('#btPackTypePills [data-pack-type="ataque"]')
            page.click('#btPackClimatePills [data-pack-climate="frio"]')
            ataque_frio_txt = page.locator("#btPackChecklist").inner_text()
            assert "Pequeño Lunch" in ataque_frio_txt and "Manta térmica" not in ataque_frio_txt and "Primera capa" not in ataque_frio_txt, f"Ataque+Frío incluyó equipo pesado: {ataque_frio_txt}"
            page.click('#btPackTypePills [data-pack-type="bolsillo"]')
            bol_txt = page.locator("#btPackChecklist").inner_text()
            assert "Equipo de bolsillo completo" in bol_txt and "Agenda, credencial y ficha de salud" in bol_txt and "3 curitas, toallitas" not in bol_txt, f"Lista De Bolsillo incorrecta: {bol_txt}"
            page.click('#btPackTypePills [data-pack-type="campamento"]')
            page.click('#btPackClimatePills [data-pack-climate="templado"]')
            page.locator("#btPackChecklist input[type='checkbox']").first.check()
            assert page.locator("#btPackCountBadge").inner_text().startswith("1 /"), "Checklist Tu Mochila no actualizó contador"
            assert "Peso empacado:" in page.locator("#btPackLoadStatus").inner_text() and "0.0 kg" not in page.locator("#btPackLoadStatus").inner_text(), "Medidor de carga no sumó peso empacado"

            page.click('#btSkillsTabs [data-skills-tab="pistas"]')
            assert page.locator("#btTracksGrid .bt-track-card").count() == 12, "Faltan 12 señales de pista"
            assert "225°" in page.locator("#btCompassBackText").inner_text(), "Contra-azimut inicial incorrecto"
            page.click('#btCompassPresets [data-compass-deg="90"]')
            assert "270°" in page.locator("#btCompassBackText").inner_text(), "Botón rápido E 90° no calculó regreso 270°"
            assert page.locator("#btFiresGrid .bt-knot-card").count() == 5, "Faltan 5 tipos de fogata"

            page.click('#btSkillsTabs [data-skills-tab="silbato"]')
            wh_txt = page.locator("#btWhistlesList").inner_text()
            assert "CC" in wh_txt and "QQ" in wh_txt and "RR" in wh_txt and "Pistas de Aventura" in wh_txt and "Carnet de Aventuras" in wh_txt, "Faltan toques o citas oficiales ASMAC en Silbato"
            assert page.locator("#btFormationDiagram svg").count() == 1, "Falta diagrama de formación"

            page.click('#btSkillsTabs [data-skills-tab="botiquin"]')
            assert page.locator("#btFirstAidGrid .bt-firstaid-card").count() >= 5, "Faltan tarjetas de primeros auxilios"
            page.click('#btSkillsTabs [data-skills-tab="practica"]')
            page.locator("#btQuizArea [data-quiz-pick]").first.click()
            assert page.locator("#btQuizArea .bt-quiz-exp").count() == 1, "Reto no mostró retroalimentación al responder"

            # Comprobar que el Buscador ya no inserta botones de salto cruzado hacia otras secciones
            page.click('.desktop-quick-nav [data-bt-go-view="inicio"]')
            page.fill("#askInput", "clave murcielago")
            page.click("#askSubmitBtn")
            page.wait_for_selector("#answerContainer:not(.hidden)", timeout=5000)
            assert page.locator("#answerBody [data-bt-jump-skill]").count() == 0, "El buscador no debe mostrar botones cruzados hacia Skills"

            # Probar modal automático de Novedades cuando cambia la versión en usuario recurrente
            wn_ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            wn_page = wn_ctx.new_page()
            wn_page.add_init_script(
                "localStorage.setItem('bt_welcome_seen_v1', '1'); localStorage.setItem('bt_last_seen_version_v1', '11.5.0'); localStorage.setItem('bt_cookie_consent_v1', 'accepted');"
            )
            wn_page.goto("http://127.0.0.1:18775/", wait_until="networkidle")
            wn_page.wait_for_selector("#whatsNewModal:not(.hidden)", timeout=4000)
            wn_txt = wn_page.locator("#whatsNewModal").inner_text()
            assert "AÑADIDO" in wn_txt.upper() and "MEJORADO" in wn_txt.upper(), f"Faltan secciones en #whatsNewModal: {wn_txt[:220]}"
            wn_page.click("#whatsNewAcceptBtn")
            wn_page.locator("#whatsNewModal").wait_for(state="hidden", timeout=3000)
            assert wn_page.evaluate("localStorage.getItem('bt_last_seen_version_v1')") == "12.2.2", "No guardó versión vista tras cerrar #whatsNewModal"
            wn_ctx.close()

            page.click('.desktop-quick-nav [data-bt-go-view="inicio"]')
            page.fill("#askInput", "Ficha especialidad en matemáticas")
            page.click("#askSubmitBtn")
            page.wait_for_selector("#answerContainer:not(.hidden)", timeout=5000)
            ans_math = page.locator("#answerBody").inner_text()
            assert "P5.1" in ans_math and "no existe actualmente" in ans_math, f"Detector FES matemáticas falló: {ans_math}"

            page.fill("#askInput", "Puedo participar sin pertenecer a un grupo pero con vigencia activa")
            page.click("#askSubmitBtn")
            page.wait_for_selector("#answerContainer:not(.hidden)", timeout=5000)
            ans_nogrp = page.locator("#answerBody").inner_text()
            assert "Estatutos 2023" in ans_nogrp and "Cambio de Grupo" in ans_nogrp and "$750" not in ans_nogrp, f"Detector sin grupo falló: {ans_nogrp}"

            page.fill("#askInput", "Con trabajo las progresiones en manada")
            page.click("#askSubmitBtn")
            page.wait_for_selector("#answerContainer:not(.hidden)", timeout=5000)
            ans_manada = page.locator("#answerBody").inner_text()
            assert "Cazaderos" in ans_manada and "P2.1" in ans_manada, f"Consulta Manada con typo falló: {ans_manada}"

            # Regresiones v10.4.0 basadas en reportes reales de telemetría
            page.fill("#askInput", "¿Qué es el CPRC y qué es el CNRC (Comité Nacional de la Red de Caminantes) y quiénes son sus integrantes actuales?")
            page.click("#askSubmitBtn")
            page.wait_for_selector("#answerContainer:not(.hidden)", timeout=5000)
            ans_cprc = page.locator("#answerBody").inner_text()
            assert ans_cprc.count("En concreto:") <= 1, f"Encabezado En concreto duplicado en CPRC/CNRC: {ans_cprc[:320]}"
            assert "1." in ans_cprc and "2." in ans_cprc and ans_cprc.index("1.") < ans_cprc.index("2."), f"Orden 1->2 incorrecto en CPRC/CNRC: {ans_cprc[:320]}"
            assert "Anamari" in ans_cprc and "CNRC" in ans_cprc, f"Faltan integrantes del CNRC: {ans_cprc[:320]}"

            page.fill("#askInput", "¿Qué es CarpetApp y para qué sirve a los Scouters?")
            page.click("#askSubmitBtn")
            page.wait_for_selector("#answerContainer:not(.hidden)", timeout=5000)
            ans_carp = page.locator("#answerBody").inner_text()
            assert "ExplorApp" in ans_carp and "Scouters" in ans_carp and "Derechos Reservados" not in ans_carp, f"CarpetApp devolvió portada o texto incompleto: {ans_carp[:260]}"

            page.fill("#askInput", "aventuas en la naturaleza")
            page.click("#askSubmitBtn")
            page.wait_for_selector("#answerContainer:not(.hidden)", timeout=5000)
            ans_av = page.locator("#answerBody").inner_text()
            assert "Aventuras en la Naturaleza" in ans_av and "Manada" in ans_av and "Clan" in ans_av, f"Typo aventuas no devolvió guía de 4 secciones: {ans_av[:260]}"

            page.fill("#askInput", "¿Qué secciones del Movimiento Scout pueden utilizar «Plantilla P2.0.1 — Anexo Evaluación Auxiliar de Acciones Educativas»?")
            page.click("#askSubmitBtn")
            page.wait_for_selector("#answerContainer:not(.hidden)", timeout=5000)
            ans_p201 = page.locator("#answerBody").inner_text()
            assert "todas las secciones" in ans_p201.lower() and "Manada" in ans_p201 and "Tropa" in ans_p201, f"P2.0.1 siguió restringida a una sola sección: {ans_p201[:260]}"

            def ask_and_verify(query, min_sources, expected_tokens, forbidden_tokens=None):
                page.fill("#askInput", query)
                page.click("#askSubmitBtn")
                page.wait_for_selector("#answerContainer:not(.hidden)", timeout=8000)
                page.wait_for_function(
                    "() => { const b = document.querySelector('#answerBody'); return b && !b.innerText.includes('Consultando los documentos oficiales') && b.innerText.trim().length > 20; }",
                    timeout=8000,
                )
                ans_txt = page.locator("#answerBody").inner_text()
                src_count = page.locator("#answerSourcesGrid .source-bottom-pill").count()
                assert src_count >= min_sources, f"Pocas fuentes ({src_count} < {min_sources}) para '{query}': {ans_txt[:220]}"
                for tok in expected_tokens:
                    assert tok.lower() in ans_txt.lower(), f"Falta '{tok}' en respuesta a '{query}': {ans_txt[:280]}"
                for bad in (forbidden_tokens or []):
                    assert bad.lower() not in ans_txt.lower(), f"Texto no deseado '{bad}' en respuesta a '{query}': {ans_txt[:280]}"
                return ans_txt

            ask_and_verify(
                "¿Qué Especialidades Scouts (FES) oficiales existen para Manada de Lobatos y Lobeznas y en qué ejes temáticos se dividen?",
                2,
                ["Reducción de Residuos", "Guardian de la moneda"],
                ["Información no disponible"],
            )
            ask_and_verify(
                "lista completa especialidades FES Manada de Lobatos ejes temáticos ODS",
                2,
                ["fichas oficiales", "P5.1"],
            )
            ask_and_verify(
                "Cómo sacar la especialidad en radioaficionado caminante",
                3,
                ["P5.1", "Radioaficionados"],
            )
            ask_and_verify(
                "Pañoleta conmemorativa",
                2,
                ["Art. 28", "durante el tiempo que dure el evento"],
                ["Información no disponible"],
            )
            ask_and_verify(
                "Cuando se usa la pañoleta nacional",
                2,
                ["Art. 27", "Dirigentes"],
            )
            ask_and_verify(
                "Se puede retrasar el pase de un elemento",
                3,
                ["25.051", "protocolo de enlace"],
            )
            ask_and_verify(
                "Grupos de comunicación",
                3,
                ["A Salvo del Peligro", "JL304"],
            )
            ask_and_verify(
                "Champions for nature",
                3,
                ["P8.1", "P8.2"],
            )
            ask_and_verify(
                "formatos de clan",
                3,
                ["P9.4", "P7.4"],
            )

            # Sincronización del menú desplegable (#navegacion-principal) con la vista activa
            page.click('.desktop-quick-nav [data-bt-go-view="skills"]')
            assert page.locator('#navegacion-principal a[data-bt-go-view="skills"]').evaluate("el => el.classList.contains('active')"), "#navegacion-principal no marcó Skills como activo"

            # Integración contextual Visor (#docModal) -> Llenar en Editor -> Editor de archivos (y filtro de 16 plantillas)
            page.click('.desktop-quick-nav [data-bt-go-view="biblioteca"]')
            page.click('#btLibraryModeBar [data-lib-mode="shelves"]')
            page.click('#libraryShelfTabs [data-shelf="formatos"]')
            page.fill("#libraryFilterInput", "FICHA SALUD 2026 EDITABLE")
            page.wait_for_timeout(200)
            page.locator("#libraryBookshelfGrid .book-read-btn").first.click()
            page.wait_for_selector("#docModal:not(.hidden)", timeout=4000)
            assert page.locator("#modalFillInEditorBtn").is_visible(), "Botón Llenar en Editor no visible para Ficha de Salud"
            page.click("#modalFillInEditorBtn")
            page.locator("#docModal").wait_for(state="hidden", timeout=3000)
            assert page.evaluate("document.documentElement.getAttribute('data-bt-active-view') === 'formatos'"), "Llenar en Editor no cambió a formatos"
            assert page.locator("#sfTemplateSelect").input_value() == "salud", "Llenar en Editor no cargó plantilla salud"
            assert page.locator('#btEditorFormatFilterBar [data-tpl-filter="all"]').is_visible(), "Falta barra de filtro #btEditorFormatFilterBar"
            page.click('#btEditorFormatFilterBar [data-tpl-filter="insignias_p9"]')
            assert page.locator('#smartFormTemplateCards [data-template-card]:not(.hidden)').count() == 4, "Filtro P9 debe mostrar exactamente 4 tarjetas"
            page.click('#btEditorFormatFilterBar [data-tpl-filter="all"]')
            assert page.locator('#smartFormTemplateCards [data-template-card]:not(.hidden)').count() == 16, "Filtro Todos debe mostrar las 16 tarjetas"
            page.click('.desktop-quick-nav [data-bt-go-view="biblioteca"]')
            page.click("#resetLibraryFiltersBtn")
            page.click('.desktop-quick-nav [data-bt-go-view="inicio"]')

            # Verificar contraste real en Modo oscuro (esperando >=350ms tras activar transiciones CSS)
            page.emulate_media(color_scheme="dark")
            page.wait_for_function("() => document.documentElement.getAttribute('data-camp-mode') === 'true'", timeout=3000)
            page.wait_for_timeout(380)

            dark_check_js = """(selList) => {
              const parseRgbAll = (str) => {
                const out = [];
                const re = /rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/g;
                let m;
                while ((m = re.exec(String(str || '')))) {
                  out.push({ r: Number(m[1]), g: Number(m[2]), b: Number(m[3]), a: m[4] === undefined ? 1 : Number(m[4]) });
                }
                return out;
              };
              const over = (fg, bg) => {
                const a = fg.a === undefined ? 1 : fg.a;
                return {
                  r: Math.round(fg.r * a + bg.r * (1 - a)),
                  g: Math.round(fg.g * a + bg.g * (1 - a)),
                  b: Math.round(fg.b * a + bg.b * (1 - a)),
                  a: 1
                };
              };
              const lum = (c) => {
                const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
              };
              const effectiveBg = (node) => {
                const base = { r: 10, g: 12, b: 28, a: 1 };
                const layers = [];
                let cur = node;
                while (cur && cur.nodeType === 1) {
                  const st = getComputedStyle(cur);
                  const sol = parseRgbAll(st.backgroundColor)[0];
                  if (sol && sol.a > 0.02) layers.unshift(sol);
                  if (st.backgroundImage && st.backgroundImage !== 'none') {
                    const stops = parseRgbAll(st.backgroundImage);
                    if (stops.length) layers.unshift(stops[0]);
                  }
                  cur = cur.parentElement;
                }
                let acc = base;
                for (const l of layers) acc = over(l, acc);
                return acc;
              };
              return selList.map((sel) => {
                const el = document.querySelector(sel);
                if (!el) return { sel, missing: true };
                const st = getComputedStyle(el);
                const bgCol = effectiveBg(el);
                const fg = parseRgbAll(st.color)[0] || { r: 248, g: 250, b: 252, a: 1 };
                const bgLum = lum(bgCol);
                const fgLum = lum(fg);
                const ratio = (Math.max(bgLum, fgLum) + 0.05) / (Math.min(bgLum, fgLum) + 0.05);
                return { sel, bgComp: bgCol, color: st.color, bgLum: Number(bgLum.toFixed(3)), ratio: Number(ratio.toFixed(2)) };
              });
            }"""

            page.click('.desktop-quick-nav [data-bt-go-view="formatos"]')
            page.click('#btEditorModeTabs [data-editor-tab="asistente"]')
            page.click('#btWizardSecPills [data-wiz-sec="manada"]')
            page.wait_for_timeout(380)
            wiz_check = page.evaluate(dark_check_js, ["#btProcedureWizard", "#btProcedureWizard h3", "#btProcedureWizard .bt-wiz-pill", "#btProcedureWizard .bt-wiz-pill.is-active"])
            for item in wiz_check:
                assert not item.get("missing"), f"Falta {item['sel']}"
                assert item["ratio"] >= 4.5, f"Bajo contraste oscuro en {item['sel']}: {item}"
            assert wiz_check[0]["bgLum"] < 0.2, f"#btProcedureWizard no tiene fondo oscuro en camp-mode: {wiz_check[0]}"

            page.click('.desktop-quick-nav [data-bt-go-view="ejes"]')
            page.click('[data-axis-pick="salud"]')
            page.wait_for_timeout(380)
            axis_check = page.evaluate(dark_check_js, [".bt-axis-card.is-salud.is-active", ".bt-axis-card.is-salud.is-active h3", ".bt-axis-card.is-salud.is-active p"])
            for item in axis_check:
                assert not item.get("missing"), f"Falta {item['sel']}"
                assert item["ratio"] >= 4.5, f"Bajo contraste oscuro en {item['sel']}: {item}"
            assert axis_check[0]["bgLum"] < 0.25, f".bt-axis-card.is-active quedó blanca en modo oscuro: {axis_check[0]}"

            page.emulate_media(color_scheme="light")
            page.wait_for_function("() => document.documentElement.getAttribute('data-camp-mode') === 'false'", timeout=3000)

            # Vista 1272px y 1200px sin desborde
            page.set_viewport_size({"width": 1272, "height": 720})
            page.wait_for_timeout(150)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Desktop 1272px horizontal overflow"
            nav_wrap_ok = page.evaluate(
                "() => { const hdr = document.querySelector('#barra-principal .header-inner'); return hdr ? hdr.scrollWidth <= hdr.clientWidth + 2 : false; }"
            )
            assert nav_wrap_ok, "Barra superior 1272px se desbordó horizontalmente"
            page.set_viewport_size({"width": 1200, "height": 820})
            page.wait_for_timeout(150)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Desktop 1200px horizontal overflow"
            nav_wrap_1200 = page.evaluate(
                "() => { const hdr = document.querySelector('#barra-principal .header-inner'); return hdr ? hdr.scrollWidth <= hdr.clientWidth + 2 : false; }"
            )
            assert nav_wrap_1200, "Barra superior 1200px se desbordó horizontalmente"

            # Vista móvil 390x844 sin desborde y prueba del Dock inferior equilibrado de 5 botones
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            mpage = mctx.new_page()
            mpage.on("pageerror", lambda err: errors.append(f"mobile pageerror: {err}"))
            mpage.goto("http://127.0.0.1:18775/", wait_until="networkidle")
            dismiss_consent(mpage)
            assert mpage.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Mobile horizontal overflow (inicio)"
            assert mpage.locator("#unifiedBottomDock .bt-dock-item").count() == 5, "Dock móvil debe tener 5 botones"
            assert mpage.locator("#navegacion-principal #openSettingsMenuBtn").count() == 0, "Ajustes no debe duplicarse en el menú"
            assert mpage.locator("#navegacion-principal #openSavedMenuBtn").count() == 0, "Guardados no debe duplicarse en el menú"
            assert mpage.locator('#navegacion-principal a[href="#aportar"]').count() == 0, "Aportar y Contacto no debe estar en el menú"
            assert (mpage.locator('#navegacion-principal a[href="#app"]').text_content() or "").strip() == "Descarga", "Enlace Descarga en el menú incorrecto"
            mpage.click("#btnHeaderSettings")
            mpage.wait_for_selector("#btSettingsModal:not(.hidden)", timeout=3000)
            assert "Modo Estándar" in mpage.locator("#labelModeFull").inner_text(), "Falta etiqueta Modo Estándar"
            assert mpage.locator("#settingsCampLabel").inner_text().strip() == "Modo oscuro", "Modo oscuro debe mostrarse sin (Campamento)"
            assert mpage.locator('#btSettingsModal [data-settings-tab="offline"]').is_visible(), "Falta pestaña App y Modo Offline en Ajustes"
            mpage.click("#closeSettingsModalBtn")
            mpage.locator("#btSettingsModal").wait_for(state="hidden", timeout=3000)
            mpage.click('#unifiedBottomDock [data-bt-go-view="guia"]')
            assert mpage.locator("#btGuideSubnav").is_visible(), "Dock móvil no abrió Guía"
            mpage.click("#navToggle")
            mpage.click('#navegacion-principal [data-bt-go-view="fogata"]')
            assert mpage.locator("#foro").is_visible(), "Menú móvil no abrió La Fogata"
            forum_fit = mpage.evaluate(
                "() => Array.from(document.querySelectorAll('#foro .forum-post-card')).every(el => el.getBoundingClientRect().right <= window.innerWidth + 1)"
            )
            assert forum_fit, "Tarjetas de foro exceden el ancho móvil"
            mpage.click('#unifiedBottomDock [data-bt-go-view="formatos"]')
            assert mpage.locator("#editor-formatos").is_visible(), "Dock móvil no abrió Formatos"
            assert mpage.locator("#smartFormWorkspace").is_visible(), "Editor Inteligente de Formatos no visible"
            assert mpage.locator("#sfTemplateSelect option").count() == 16, "Se esperaban 16 plantillas en sfTemplateSelect"

            # Probar Asistente en 3 pasos (pestaña dedicada) y apertura directa de plantilla P9
            mpage.click('#btEditorModeTabs [data-editor-tab="asistente"]')
            mpage.click('[data-wiz-sec="tropa"]')
            mpage.click('[data-wiz-goal="insignia_final"]')
            assert "Águila Real" in mpage.locator("#btWizardResult").inner_text(), "Wizard no generó paquete de Tropa"
            mpage.click('[data-wiz-open-tpl="p9"]')
            assert mpage.locator("#sfTemplateSelect").input_value() == "p9", "Wizard no seleccionó plantilla p9"

            # Probar Checklist de Progresión (pestaña dedicada) + balance de 4 Ejes PJOS + paso en 1 clic
            mpage.click('#btEditorModeTabs [data-editor-tab="progresion"]')
            assert mpage.locator("#btProgressionChecker").is_visible(), "Falta Checklist de Progresión"
            mpage.click('[data-prog-sec="tropa"]')
            assert "Rumbo Tortuga Lora" in mpage.locator("#btProgAxisBalance").inner_text(), "Balance de 4 Ejes en Tropa no mostró Rumbo Tortuga Lora"
            mpage.click('#btProgAxisBalance [data-prog-axis-toggle="salud"]')
            assert "1 / 4 Ejes PJOS" in mpage.locator("#btProgAxisBalance").inner_text(), "Toggle de eje en Progresión no actualizó estado"
            first_prog_chk = mpage.locator('#btProgChecklistBody [data-prog-check]').first
            if not first_prog_chk.is_checked():
                first_prog_chk.check()
            mpage.click("#btProgOpenFormBtn")
            assert mpage.locator("#sfTemplateSelect").input_value() == "p9", "Checklist no abrió P9"

            # Probar vista previa live <canvas>, checkbox interactivo y firma digital
            mpage.select_option("#sfTemplateSelect", "p1")
            mpage.click('[data-sf-mob-pane="preview"]')
            mpage.wait_for_selector("#sfDocumentSheet canvas.bt-sf-preview-canvas", timeout=4000)
            mpage.click('[data-sf-mob-pane="edit"]')
            p1_chk = mpage.locator('#sfFormFieldsContainer [data-sf-check="apoyo_si"]')
            p1_chk.check()
            assert p1_chk.is_checked(), "Checkbox de P1.0.1 no se marcó"
            mpage.click('[data-sig-mode="draw"]')
            assert mpage.locator("#btSigPadCanvas").is_visible(), "Lienzo de firma táctil no se mostró"
            mpage.click('[data-sig-mode="blank"]')

            # Probar QR Offline de Autollenado (pestaña Perfil local) y su enlace ?af=
            mpage.click('#btEditorModeTabs [data-editor-tab="perfil"]')
            mpage.fill("#afName", "Scout Prueba QR")
            mpage.fill("#afGroup", "Grupo 15")
            mpage.click("#btnQrAutofillProfile")
            mpage.wait_for_selector("#btAutofillQrModal:not(.hidden)", timeout=3000)
            assert mpage.locator("#btAutofillQrSvgWrap svg").count() == 1, "QR SVG no se generó"
            qr_url = mpage.locator("#btAutofillQrUrlInput").input_value()
            assert "?af=" in qr_url, "URL QR de perfil no contiene ?af="
            mpage.click("#btnCloseAutofillQrModal")
            mpage.locator("#btAutofillQrModal").wait_for(state="hidden", timeout=3000)
            mpage.click('#btEditorModeTabs [data-editor-tab="editor"]')

            mpage.select_option("#sfTemplateSelect", "jl304")
            mpage.click("#btnSfApplyProfile")
            mpage.click('[data-sf-mob-pane="preview"]')
            mpage.wait_for_timeout(180)
            assert mpage.locator("#sfDocumentSheet canvas.bt-sf-preview-canvas").count() == 2, "Hoja JL304 debe renderizar 2 canvas en vivo"
            assert mpage.locator("#sfDocumentSheet canvas.bt-sf-preview-canvas").first.is_visible(), "Canvas JL304 no visible en pestaña Vista previa móvil"

            # Probar firma multifirmante real en JL304 (Autorización superior + Medios inferior)
            mpage.click('[data-sf-mob-pane="edit"]')
            assert mpage.locator('#btSigSlotTabs [data-sig-slot]').count() == 2, "JL304 debe mostrar 2 firmantes (Padre y Madre)"
            mpage.fill('#sfFormFieldsContainer [data-sf-field="parent1Name"]', "Tutor Prueba E2E")
            mpage.click('#btSigSlotTabs [data-sig-slot="padre"]')
            mpage.click('[data-sig-mode="draw"]')
            mpage.click('[data-sig-ink="#1d4ed8"]')
            mpage.locator("#btSigPadCanvas").evaluate("el => el.scrollIntoView({ behavior: 'instant', block: 'center' })")
            mpage.wait_for_timeout(60)
            pad_box = mpage.locator("#btSigPadCanvas").bounding_box()
            assert pad_box and pad_box["width"] > 100, "Bounding box inválido para #btSigPadCanvas"
            mpage.mouse.move(pad_box["x"] + 25, pad_box["y"] + 45)
            mpage.mouse.down()
            mpage.mouse.move(pad_box["x"] + 90, pad_box["y"] + 22, steps=6)
            mpage.mouse.move(pad_box["x"] + 165, pad_box["y"] + 58, steps=6)
            mpage.mouse.up()
            mpage.click("#btSigSavePadBtn")
            mpage.click('[data-sf-mob-pane="preview"]')
            mpage.wait_for_timeout(320)
            jl_blue = mpage.evaluate(
                """() => {
                  const c = document.querySelectorAll('#sfDocumentSheet canvas.bt-sf-preview-canvas')[1];
                  const ctx = c.getContext('2d');
                  const countBlue = (x0p, x1p, y0p, y1p) => {
                    const x0 = Math.floor(c.width * x0p), x1 = Math.floor(c.width * x1p);
                    const y0 = Math.floor(c.height * y0p), y1 = Math.floor(c.height * y1p);
                    const d = ctx.getImageData(x0, y0, Math.max(1, x1 - x0), Math.max(1, y1 - y0)).data;
                    let cnt = 0;
                    for (let i = 0; i < d.length; i += 4) {
                      if (d[i+2] > d[i] + 30 && d[i+2] > 120) cnt++;
                    }
                    return cnt;
                  };
                  return {
                    topLeft: countBlue(0.121, 0.401, 0.301, 0.344),
                    botLeft: countBlue(0.121, 0.401, 0.775, 0.817)
                  };
                }"""
            )
            assert jl_blue["topLeft"] > 20, f"Firma JL304 superior izquierda vacía: {jl_blue}"
            assert jl_blue["botLeft"] > 20, f"Firma JL304 Medios izquierda vacía: {jl_blue}"

            # Probar firma dual (Tutor y Titular) en Ficha de Salud (Hoja 2)
            mpage.click('[data-sf-mob-pane="edit"]')
            mpage.select_option("#sfTemplateSelect", "salud")
            assert mpage.locator('#btSigSlotTabs [data-sig-slot]').count() == 2, "Ficha de Salud debe mostrar Tutor y Titular"
            for sid in ("tutor", "titular"):
                mpage.click(f'#btSigSlotTabs [data-sig-slot="{sid}"]')
                mpage.click('[data-sig-mode="draw"]')
                mpage.locator("#btSigPadCanvas").evaluate("el => el.scrollIntoView({ behavior: 'instant', block: 'center' })")
                mpage.wait_for_timeout(60)
                pb = mpage.locator("#btSigPadCanvas").bounding_box()
                mpage.mouse.move(pb["x"] + 28, pb["y"] + 48)
                mpage.mouse.down()
                mpage.mouse.move(pb["x"] + 140, pb["y"] + 28, steps=6)
                mpage.mouse.move(pb["x"] + 190, pb["y"] + 54, steps=4)
                mpage.mouse.up()
                mpage.click("#btSigSavePadBtn")
            mpage.click('[data-sf-mob-pane="preview"]')
            mpage.wait_for_timeout(240)
            salud_blue = mpage.evaluate(
                """() => {
                  const c = document.querySelectorAll('#sfDocumentSheet canvas.bt-sf-preview-canvas')[1];
                  const ctx = c.getContext('2d');
                  const countBlue = (x0p, x1p, y0p, y1p) => {
                    const x0 = Math.floor(c.width * x0p), x1 = Math.floor(c.width * x1p);
                    const y0 = Math.floor(c.height * y0p), y1 = Math.floor(c.height * y1p);
                    const d = ctx.getImageData(x0, y0, Math.max(1, x1 - x0), Math.max(1, y1 - y0)).data;
                    let cnt = 0;
                    for (let i = 0; i < d.length; i += 4) {
                      if (d[i+2] > d[i] + 30 && d[i+2] > 120) cnt++;
                    }
                    return cnt;
                  };
                  return {
                    tutor: countBlue(0.112, 0.377, 0.660, 0.722),
                    titular: countBlue(0.622, 0.887, 0.660, 0.722)
                  };
                }"""
            )
            assert salud_blue["tutor"] > 20, f"Firma Tutor en Ficha de Salud vacía: {salud_blue}"
            assert salud_blue["titular"] > 20, f"Firma Titular en Ficha de Salud vacía: {salud_blue}"
            mpage.click('[data-sf-mob-pane="edit"]')
            for sid in ("tutor", "titular"):
                mpage.click(f'#btSigSlotTabs [data-sig-slot="{sid}"]')
                mpage.click('[data-sig-mode="blank"]')

            editor_fit = mpage.evaluate(
                "() => Array.from(document.querySelectorAll('#editor-formatos .editor-format-card')).every(el => el.getBoundingClientRect().right <= window.innerWidth + 1)"
            )
            assert editor_fit, "Tarjetas de editor exceden el ancho móvil"

            # Probar traducción EN completa y escala tipográfica
            mpage.click("#btnHeaderSettings")
            mpage.wait_for_selector("#btSettingsModal:not(.hidden)", timeout=3000)
            mpage.click('[data-font-scale="115"]')
            assert mpage.evaluate("document.documentElement.getAttribute('data-bt-font-scale')") == "115", "Escala 115 no aplicada"
            mpage.click('[data-lang-choice="en"]')
            assert "Search" in mpage.locator(".btn-hero-primary").inner_text(), "Traducción EN no se aplicó en Hero"
            mpage.click('[data-lang-choice="es"]')
            mpage.click("#closeSettingsModalBtn")
            mpage.locator("#btSettingsModal").wait_for(state="hidden", timeout=3000)

            mpage.click('#unifiedBottomDock [data-bt-go-view="inicio"]')
            mpage.fill("#askInput", "P8.8")
            mpage.click("#askForm button[type='submit']")
            mpage.wait_for_selector("#answerContainer:not(.hidden)", timeout=5000)
            assert "P8.1" in mpage.locator("#answerBody").inner_text(), "Detector P8.8 no mostró rango real de serie P8"
            assert mpage.locator("#btnSpeakAnswer").is_visible(), "Falta botón Escuchar en respuesta"
            assert mpage.locator("#btnShareAnswerLink").is_visible(), "Falta botón Compartir enlace en respuesta"
            assert mpage.locator("#btnPrintAnswerPdf").is_visible(), "Falta botón Imprimir / PDF en respuesta"

            # Probar consulta real de telemetría: Abandono (JL308 / JL310)
            mpage.fill("#askInput", "Abandono")
            mpage.click("#askForm button[type='submit']")
            mpage.wait_for_function(
                "() => { const el = document.getElementById('answerBody'); return Boolean(el && el.innerText.includes('JL310')); }",
                timeout=5000,
            )
            ab_text = mpage.locator("#answerBody").inner_text()
            assert "JL308" in ab_text and "tinta azul" in ab_text.lower(), f"Respuesta Abandono incompleta: {ab_text[:200]}"

            # Probar consulta real de telemetría (22 dic): participacion menores (JL306 + JL302 + JL304)
            mpage.fill("#askInput", "participacion menores")
            mpage.click("#askForm button[type='submit']")
            mpage.wait_for_function(
                "() => { const el = document.getElementById('answerBody'); return Boolean(el && el.innerText.includes('JL306')); }",
                timeout=5000,
            )
            pm_text = mpage.locator("#answerBody").inner_text()
            assert "JL306" in pm_text and "JL302" in pm_text and "JL304" in pm_text, f"Respuesta participacion menores incompleta: {pm_text[:220]}"

            # Verificar pestaña oficial Foros y Red + Estudio de Compartir WhatsApp/Instagram + deep-link sin modal bloqueante
            mpage.goto("http://127.0.0.1:18775/?vista=guia&tab=foros", wait_until="load")
            mpage.wait_for_selector("#foros:not(.bt-view-hidden):not(.bt-subpanel-hidden)", timeout=5000)
            assert "NO se les dice «foristas»" in mpage.locator("#foros").inner_text(), "Falta aclaración oficial de no decir foristas"
            mpage.locator("#btForosSubTabs [data-foros-tab='evaluacion']").click()
            assert "95 pts" in mpage.locator("#foros [data-foros-pane='evaluacion']").inner_text(), "Faltan criterios de evaluación en Foros"
            mpage.locator("#btForosShareBtn").click()
            mpage.wait_for_selector("#btShareStudioModal:not(.hidden)", timeout=4000)
            assert mpage.locator("#btSharePreviewCanvas").evaluate("el => el.width === 1080 && el.height === 1920"), "Canvas 9:16 no tiene dimensión esperada"
            mpage.locator("#btShareFormatTabs [data-share-format='square']").click()
            assert mpage.locator("#btSharePreviewCanvas").evaluate("el => el.width === 1080 && el.height === 1080"), "Canvas 1:1 no cambió dimensión"
            mpage.locator("#closeShareStudioBtn").click()
            mpage.locator("#btShareStudioModal").wait_for(state="hidden", timeout=3000)

            # Deep link frío (?q=...) en contexto nuevo NO debe mostrar modal bloqueante de bienvenida
            dl_ctx = browser.new_context(viewport={"width": 390, "height": 844})
            dl_ctx.route("**/formsubmit.co/**", trap_telemetry)
            dl_ctx.route("**/workers.dev/**", trap_telemetry)
            dl_page = dl_ctx.new_page()
            dl_page.goto("http://127.0.0.1:18775/?q=se+les+dice+foristas", wait_until="load")
            dl_page.wait_for_selector("#answerContainer:not(.hidden)", timeout=8000)
            assert dl_page.locator("#welcomeModal:not(.hidden)").count() == 0, "El modal de bienvenida bloqueó un enlace directo ?q="
            dl_page.wait_for_function(
                "() => { const el = document.getElementById('answerBody'); return Boolean(el && !el.innerText.includes('Consultando') && el.innerText.includes('Representantes Juveniles')); }",
                timeout=12000,
            )
            dl_ans = dl_page.locator("#answerBody").inner_text()
            assert "Representantes Juveniles" in dl_ans and "CPRC" in dl_ans, f"Respuesta Foros incompleta: {dl_ans[:220]}"
            seo_res = dl_page.goto("http://127.0.0.1:18775/guias/foros-provinciales-coordinadores/", wait_until="load")
            assert seo_res and seo_res.status == 200, "Página SEO de Foros no respondió 200"
            assert "FAQPage" in dl_page.content(), "Falta JSON-LD FAQPage en guía SEO"
            dl_ctx.close()

            # Regresar a móvil principal para probar Modo oscuro y listón diagonal
            mpage.goto("http://127.0.0.1:18775/", wait_until="load")
            dismiss_consent(mpage)

            # Probar Modo oscuro visible en móvil, detección automática y ausencia de desbordamiento con listón diagonal
            mob_clip = mpage.locator(".brand-logo").evaluate("el => getComputedStyle(el).clipPath")
            assert "polygon" in str(mob_clip), f"Falta clip-path diagonal móvil en .brand-logo: {mob_clip}"
            assert mpage.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Mobile overflow tras listón diagonal v11.4.0"
            assert mpage.locator("#btnToggleCampMode").is_visible(), "Botón Modo oscuro oculto en móvil"
            mpage.emulate_media(color_scheme="dark")
            mpage.wait_for_function("() => document.documentElement.getAttribute('data-camp-mode') === 'true'", timeout=3000)
            mpage.emulate_media(color_scheme="light")
            mpage.wait_for_function("() => document.documentElement.getAttribute('data-camp-mode') === 'false'", timeout=3000)
            mctx.close()
            ctx.close()
            browser.close()

            if test_webkit:
                wbrowser = p.webkit.launch()
                wctx = wbrowser.new_context(
                    viewport={"width": 390, "height": 844},
                    has_touch=True,
                    user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1",
                )
                wpage = wctx.new_page()
                wpage.on("pageerror", lambda err: errors.append(f"webkit pageerror: {err}"))
                wpage.goto("http://127.0.0.1:18775/#app", wait_until="load")
                wpage.wait_for_selector("#appDetectedOsBadge", timeout=6000)
                dismiss_consent(wpage)
                badge = wpage.locator("#appDetectedOsBadge").inner_text()
                assert "iPhone / iPad" in badge, f"iOS detection failed: {badge}"
                assert wpage.locator("#iosOfflineCard").is_visible(), "iOS offline card no visible"
                wpage.goto("http://127.0.0.1:18775/?q=Eagle+Scout", wait_until="load")
                dismiss_consent(wpage)
                wpage.wait_for_selector("#answerContainer:not(.hidden)", timeout=8000)
                wpage.wait_for_function(
                    "() => { const el = document.getElementById('answerBody'); return Boolean(el && (el.innerText.includes('Águila Real') || el.innerText.includes('Baden Powell'))); }",
                    timeout=12000,
                )
                wans = wpage.locator("#answerBody").inner_text()
                assert "Águila Real" in wans or "Baden Powell" in wans, "Deep link ?q=Eagle+Scout falló en WebKit"
                wctx.close()
                wbrowser.close()
    finally:
        server.shutdown()

    assert not telemetry_reqs, f"Fuga de telemetría en localhost: {telemetry_reqs}"
    assert not errors, f"Errores en consola/JS: {errors}"
    print("SMOKE_E2E_OK", {"webkit": test_webkit, "errors": len(errors), "telemetry_leaks": len(telemetry_reqs)})


if __name__ == "__main__":
    run_e2e("--webkit" in sys.argv)

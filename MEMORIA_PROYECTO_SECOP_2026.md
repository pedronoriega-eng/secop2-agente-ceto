# MEMORIA TÉCNICA Y DE NEGOCIO — PROYECTO SECOP II 2026
**Institución Beneficiaria:** Corporación Escuela Tecnológica del Oriente (Bucaramanga, Santander, Colombia)  
**Última Actualización:** 30 de Noviembre de 2026  
**Versión:** 5.0.0 (Reactivación Cloud Ilimitada en Repositorio Público + Cifrado LibSodium de Secretos + Auditoría de Indicadores Híbridos CETO)



---

## 1. Contexto Institucional de la IES

La **Corporación Escuela Tecnológica del Oriente** es una Institución de Educación Superior (IES) privada ubicada en Bucaramanga, Santander.

### Áreas de Oferta e Idoneidad Institucional:
1. **Educación y Pedagogía:** Capacitación docente, pedagogía, bilingüismo, tecnología educativa, planes de formación continuada, diplomados y talleres institucionales.
2. **Administración y Ciencias Económicas:** Gestión pública, talento humano, clima organizacional, planes de bienestar laboral municipal, logística y administración.
3. **Seguridad y Salud en el Trabajo (SST) e Higiene Industrial:** La institución cuenta con **LICENCIA VIGENTE COMO PERSONA JURÍDICA** para ofertar y prestar servicios de SST e Higiene Industrial.
4. **Tecnología e Informática:** Software, desarrollo de sistemas, TIC y computación.
5. **Ciencias Sociales y Proyección Social:** Desarrollo comunitario, nutrición/alimentación y proyección social.

### Restricciones Críticas de Capacidad:
- ❌ **NO Ingenierías Civiles / Consultoría Técnica de Campo:** La institución NO cuenta con facultad ni programas de ingeniería civil, ambiental, estructural o infraestructura. **NO APLICA** para ofertar de manera individual en contrataciones puras de ingeniería.
- ❌ **NO Ciencias de la Salud propias:** No cuenta con programas de medicina/enfermería directos. Procesos de Equipos Básicos de Salud (EBS), Atención Primaria en Salud (APS) u hospitales requieren **OBLIGATORIAMENTE CONVENIO / CONSORCIO**.

---

## 2. Reglas de Negocio y Correcciones Obligatorias

### Regla 1: Filtro Estricto de Modalidades Suscribibles en SECOP II
Se deben **excluir** todas las modalidades donde un proveedor registrado no pueda suscribirse/ofertar en línea:
- 🚫 **EXCLUIDAS:** Contratación de Régimen Especial, Contratación Directa, Solicitud de Información a Proveedores, Enajenación de Bienes.
- ✅ **PERMITIDAS (443 procesos 2026):** Mínima Cuantía, Concurso de Méritos Abierto, Selección Abreviada de Menor Cuantía, Selección Abreviada Subasta Inversa, Licitación Pública.

### Regla 2: Objeto Contractual 100% Íntegro
El campo `Objeto_Contractual` debe estar **COMPLETO**, sin recortes ni puntos suspensivos (`...`), tal y como aparece publicado en el SECOP II.

### Regla 3: Código de Colores Estricto en Excel
- 🟢 **VERDE (`#E2EFDA` / Texto `#375623`):** `POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)` / Participación Sola.
- 🟡 **AMARILLO (`#FFF2CC` / Texto `#7F6000`):** `CONVENIO / ALIANZA CON OTRAS INSTITUCIONES O EMPRESAS`.

### Regla 4: Proceso Prioritario Fila 1
El proceso **`SAMC-SVCH-SGG-399-2026`** (Municipio de San Vicente de Chucurí, $103.7M COP, Cierre 2026-09-09, Plan de Bienestar y Capacitación) debe ubicarse **SIEMPRE en la Fila 1** de la pestaña "Convocatorias Aplicables 2026" en color **VERDE**.

### Regla 5: Exclusión de Persona Natural
Cualquier proceso de contratación directa orientado a persona natural (docentes hora cátedra, honorarios individuales) queda clasificado como **NO APLICA**.

### Regla 6: Procesos en SST e Higiene Industrial
Dado que la institución posee Licencia de Persona Jurídica habilitada, todos los procesos de SST/Higiene Industrial se clasifican como **POSTULACIÓN INDIVIDUAL (VERDE)**.

### Regla 7: Sincronización Doble Entregable
Ante cualquier ajuste en los datos o criterios, se deben **REGENERAR SIMULTÁNEAMENTE** los dos entregables:
1. `Convocatorias SECOP_2026.xlsx`
2. `Convocatorias SECOP_2026.pdf`

### Regla 8: Panel Ejecutivo Unificado en 1 Solo Slide para Altos Directivos
La Diapositiva 2 del PDF de presentación debe integrar en **un solo diseño horizontal de 2 columnas lado a lado**:
- Tarjetas KPI superiores (Consultadas: 443, Activas: 3, Sola: 1, Convenio: 2).
- Columna Izquierda: Tabla Consolidada por Tipo de Servicio con presupuestos COP.
- Columna Derecha: Tabla Desglose Individual de las **3 Convocatorias ACTIVAS** ($34.956.701.633 COP total) con sus presupuestos individuales, códigos, entidades y fechas de cierre.
- Banner de Dictamen Ejecutivo para Altos Directivos.

---

## 2.1 Estado de Aprobaciones y Límites de Alcance (Corte 30 de Noviembre de 2026)

Para garantizar total transparencia técnica y continuidad entre sesiones, a continuación se consigna el estado explícito de lo que fue aprobado, implementado, o descartado tras la sesión diagnóstica del 30 de noviembre de 2026:

### A. Decisiones y Componentes Aprobados (En Producción 24/7):
1. **Paso a Repositorio Público en GitHub:**
   - **Repositorio:** `https://github.com/pedronoriega-eng/secop2-agente-ceto`
   - **Motivo técnico:** Los repositorios privados consumían la cuota de 2.000 minutos mensuales de GitHub Actions, lo que causó el apagón del servicio entre el 19 y el 30 de noviembre. Al ser público, GitHub Actions otorga minutos de ejecución gratuitos e ilimitados de por vida para Linux runners.
2. **Blindaje Criptográfico y Saneamiento Total de Secretos:**
   - Se purgó del código cualquier contraseña o dato sensible en texto plano.
   - Se reinicializó el árbol Git en una rama huérfana limpia `master`, eliminando el historial anterior que contenía credenciales antiguas.
   - Las 6 credenciales del sistema (`SMTP_SERVER`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SECOP_USER`, `SECOP_PASS`) se gestionan exclusivamente mediante secretos cifrados en GitHub Actions usando la API de GitHub con LibSodium (`SealedBox`).
   - El archivo `.env` local permanece estrictamente protegido en `.gitignore` y jamás se sincroniza con el repositorio.
3. **Optimización del Workflow en la Nube (`secop_agent_cloud.yml`):**
   - Se redujo el tiempo de ejecución de ~5 minutos a solo 77 segundos al eliminar la descarga en frío de Chromium y dependencias pesadas no utilizadas en modo autónomo.
   - Se agregó control de concurrencia (`concurrency`) y sincronización limpia (`git pull --rebase origin master`) previa al push para evitar conflictos entre runners.
   - Programación activa: barrido horario de novedades al minuto 7 (`7 * * * *`) y consolidado diario a las 7:00 AM hora Bogotá (`3 12 * * *`).
4. **Ingesta Oficial mediante API SODA de Colombia Compra Eficiente:**
   - La ingesta se realiza directamente a través de `datos.gov.co/resource/p6dx-8zbt.json`, asegurando el 100% de los metadatos contractuales (objeto íntegro sin truncar, presupuesto oficial, modalidad, fechas de cierre exactas y datos de la entidad) sin exponer el agente a bloqueos de IP ni retos anti-bot.
5. **Arquitectura de Evaluación de Indicadores Híbrida (Capa 1 y Capa 2):**
   - **Capa 2 (Automática en Nube):** Cálculo dinámico de exigencias normativas basadas en la cuantía oficial (CT ≥ 10% presupuesto, Liquidez ≥ 1.20, Endeudamiento ≤ 70%) para evaluar el cumplimiento frente al RUP de CETO ($Liq = 0.66$, $End = 50\%$, $CT = -\$855.2\text{M COP}$).
   - **Capa 1 (Lectura Local de Pliegos Reales):** Módulo `secop_document_extractor.py` habilitado. Si el usuario descarga pliegos oficiales (PDF o DOCX) desde su navegador y los deposita en `pliegos_descargados/<ID_PROCESO>/`, el sistema extrae automáticamente los indicadores reales firmados por la entidad.

### B. Opciones Evaluadas y No Aprobadas / Descartadas:
1. **Despliegue Interactivo de Pantalla con reCAPTCHA a las 8:00 AM:**
   - **Propuesta:** Abrir una ventana interactiva en la pantalla del computador a las 8:00 AM para que el usuario marcara manualmente "No soy un robot" en SECOP II y luego el agente descargara los pliegos directamente desde el portal web `community.secop.gov.co`.
   - **Dictamen y Decisión:** Descartado formalmente por instrucción del usuario (*"ok entiendo, entonces no. deja todo como viene funcionado y que se envien las notificaciones automaticas al rector y a planeacion en los horarios ya establecidos"*) y por directiva técnica inviolable: GitHub Actions corre en servidores Linux remotos desatendidos sin pantalla física, y las políticas de seguridad impiden la automatización, evasión o coordinación de mecanismos anti-bot (GoogleReCaptcha).
2. **Scraping Web Headless Directo en Portal VORTAL:**
   - Descartado porque la pasarela WAF de SECOP II bloquea sistemáticamente navegadores headless redirigiendo a reCAPTCHA, impidiendo la descarga desatendida.
3. **Tareas Programadas Locales en Windows:**
   - Descartadas y eliminadas del Programador de Tareas local para evitar duplicación de correos y asegurar que el sistema funcione 24/7 sin depender de que la PC personal esté encendida.

---

## 3. Reglas Inviolables del Agente Autónomo (MAPE-K)

### Regla 9 (INVIOLABLE): Fechas de Cierre Reales YYYY-MM-DD (0% "Ver SECOP II")
Cada convocatoria reportada por el agente debe exhibir obligatoriamente su fecha de cierre exacta en formato `YYYY-MM-DD`. **Queda estrictamente prohibido** desplegar textos de relleno como `"Ver SECOP II"`, `"N/D"` o `"Ver cronograma"`. Todo proceso que carezca de fecha de cierre pública y vigente es automáticamente excluido.

### Regla 10 (INVIOLABLE): Despliegue 24/7 en Nube (Sin Computador Encendido) + Consolidado 7:00 AM Bogotá
1. **Infraestructura Cloud Autónomo (GitHub Actions):** El agente se ejecuta en contenedores de Linux/Cloud en la Nube mediante el archivo `.github/workflows/secop_agent_cloud.yml`. No requiere que ningún equipo físico permanezca encendido ni conectado a internet.
2. **Consolidado Diario a las 7:00 AM Hora Bogotá Colombia:** Cada mañana a las 7:00 AM (`07:00:00 UTC-5`), el agente auto-detecta el horario y despacha el reporte consolidado completo de todas las convocatorias vigentes aplicables a CETO.
3. **Alertas Instantáneas por Novedades (Barrido T-60 min):** Durante el resto del día (cada 60 minutos), el agente realiza un escaneo automático. Si detecta una nueva convocatoria publicada en SECOP II, envía de inmediato la alerta por correo electrónico. Si no hay novedades en la hora, omite el correo para no saturar la bandeja.

### Regla 11 (INVIOLABLE): Reintentos SMTP y Resiliencia ante Apagado / Suspensión de PC
Dado que el agente se ejecuta localmente en la máquina física o en Nube, implementa reintentos SMTP automáticos (3 intentos x 10s) para asegurar el despacho resiliente ante cualquier micro-corte de red.

### Regla 12 (INVIOLABLE): Cuadro Resumen Consolidado por 7 Categorías de Ente
El correo electrónico maquetado en HTML debe incluir antes del detalle matricial un **Cuadro Resumen de Convocatorias Activas** desglosado estrictamente por los 7 entes estatales:
1. Ministerio del Trabajo
2. Ministerio de Educación Nacional
3. ICBF (Bienestar Familiar)
4. Cajas de Compensación Familiar
5. Alcaldías / Municipios
6. Gobernaciones / Departamentos
7. Otros Entes Estatales

### Regla 13 (INVIOLABLE): Filtro Case-Insensitive de Contratación Directa (0% Persona Natural)
Se descarta en forma silenciosa cualquier proceso de `"Contratación directa"` (sin importar uso de mayúsculas, minúsculas o tildes) para garantizar cero falsos positivos de contratación individual a persona natural o CPS no abiertos a concurso público.

### Regla 15 (INVIOLABLE): Actualización Automática Obligatoria de la Memoria Interna (`MEMORIA_PROYECTO_SECOP_2026.md`)
Cada modificación, corrección o cambio aprobado en el código, arquitectura o flujos de trabajo debe ser registrado inmediatamente en la memoria técnica e histórica (`MEMORIA_PROYECTO_SECOP_2026.md`) para garantizar continuidad de contexto ininterrumpida entre sesiones.

### Regla 16 (INVIOLABLE — MÁXIMA PRIORIDAD): Escaneo Obligatorio del TÍTULO por Palabras Clave
El agente DEBE revisar el **título completo** (`nombre_del_procedimiento`) **y** el objeto (`descripci_n_del_procedimiento`) de TODA convocatoria vigente en SECOP II. Si contiene cualquiera de estas palabras (sin importar mayúsculas, minúsculas, tildes o plural):

> **Capacitación, capacitaciones, educación, formación, formaciones, virtualidad, virtualización, curso, cursos, seminario, seminarios, diplomado, diplomados, PIC, Beca, becas**

entonces el proceso **se evalúa obligatoriamente en detalle** contra los requisitos ya establecidos:
1. Modalidad suscribible (Reglas 1 y 13).
2. Fecha de cierre real y vigente (Regla 9).
3. Presupuesto oficial ≥ $100.000.000 COP (Regla imperativa).
4. No persona natural / honorarios (Regla 5).
5. Idoneidad RUP e indicadores financieros → **SOLA** o **CONVENIO**.

**Prohibiciones técnicas derivadas:**
- ❌ Prohibido buscar en la API con `like '%capacitacion%'` (es sensible a mayúsculas y tildes). Obligatorio usar `upper(campo) like '%CAPACITACI%'` sobre título **y** descripción.
- ❌ Prohibido truncar resultados con `$limit` fijo sin paginar.
- ❌ Prohibido descartar en silencio: las exclusiones sectoriales se evalúan por **palabra completa** y cada descarte queda registrado con su motivo exacto.
- ❌ Nombres de entidades ("Secretaría de Educación", "Institución Educativa", "Centro de Formación") se filtran del texto antes de evaluar.
- ✅ Cada ejecución genera `auditoria_palabras_clave_titulo.json` con TODOS los procesos vigentes con palabra clave, su resultado (NOTIFICABLE / DESCARTADO) y el **motivo exacto** de cada descarte.

---

## 4. Estado de los Entregables y Convocatorias ACTIVAS (Corte 30 de Noviembre de 2026)

- **Total Registros Históricos 2026 Analizados:** 218,760
- **Excluidos por Modalidad No Suscribible:** 218,317
- **Convocatorias Escaneadas en Ejecución Reciente:** 1,039
- **Convocatorias ACTIVAS Vigentes Elegibles para CETO:** 45
- **Estado de Despacho:** Consolidado diario de 45 convocatorias despachado con éxito vía SMTP (`OK_DESPACHADO_SMTP_REAL`) a Rectoría, Planeación y Pedro Noriega.
- **Estado de GitHub Actions:** Run #1049 ejecutado con éxito total (`success`) en 77 segundos (commit `8e65142`).
- **Catálogo de Entregables Sincronizados:**
  - `agent_secop_mapek.py`: Agente autónomo licitatorio MAPE-K v5.0.0.
  - `.github/workflows/secop_agent_cloud.yml`: Workflow 24/7 en Nube con concurrencia y rebase automático.
  - `secop_document_extractor.py`: Extractor local de pliegos PDF/DOCX mediante pdfplumber y regex.
  - `sincronizar_secretos_github.py`: Sincronizador de secretos cifrados vía PyNaCl / LibSodium.
  - `PROJECT_CONTEXT.json`: Matriz de estado y configuración contextual del proyecto.
  - `MEMORIA_PROYECTO_SECOP_2026.md`: Memoria histórica inmutable y reglas de negocio.
  - `audit_logs.json`: Bitácora inmutable de auditoría (449 ejecuciones históricas, 212 procesos rastreados).
  - `auditoria_palabras_clave_titulo.json`: Auditoría por palabras clave en títulos de procesos.

---

## 5. Registro de Versiones

### Versión v5.0.0 (Reactivación Cloud Ilimitada en Repositorio Público + Cifrado LibSodium de Secretos + Auditoría de Indicadores Híbridos CETO) - 30 de Noviembre de 2026
- **Diagnóstico Forense de la Interrupción (19-30 Nov):** Se identificó que la detención de alertas provino del agotamiento del límite mensual de 2.000 minutos de GitHub Actions en repositorio privado, debido a la malla de crons sin concurrencia.
- **Migración a Repositorio Público:** Repositorio transformado a público en `https://github.com/pedronoriega-eng/secop2-agente-ceto`, desbloqueando ejecución ilimitada y gratuita 24/7.
- **Saneamiento y Purga de Credenciales:** Limpieza integral del código fuente (eliminado fallback de contraseña en texto plano en `agent_secop_mapek.py`), reconstrucción del árbol Git en rama huérfana limpia `master` e incorporación de `.env` en `.gitignore`.
- **Cifrado Asimétrico LibSodium (`sincronizar_secretos_github.py`):** Carga automatizada y cifrada de las 6 credenciales operativas en GitHub Actions Secrets mediante PyNaCl (`SealedBox`).
- **Optimización de GitHub Actions:** Eliminación de descarga de Chromium en frío, configuración de concurrencia y rebase previo a push. Reducción de tiempo por ejecución de ~5 min a 77 s (Run #1049 en verde).
- **Consolidado Despachado:** Envío exitoso del reporte con 45 convocatorias vigentes a `rectoria@tecnologicadeloriente.edu.co`, `planeacion@tecnologicadeloriente.edu.co` y `pedro.noriega@gmail.com`.
- **Definición de Alcance de Pliegos:** Descarte de interacción manual con reCAPTCHA en pantalla. Mantenimiento de ingesta oficial 100% SODA en nube + módulo local opcional `secop_document_extractor.py` para pliegos descargados manualmente.

### Versión v4.7.2 (Purga Total PAE / Mantenimiento Locativo / Aviación + Sugerencia Automática de Aliados Estratégicos para Convenios) - 09 de Octubre de 2026
- **Exclusión Absoluta de Alimentación Escolar (PAE):** Inclusión de filtros infranqueables para suministro de alimentos, raciones industrializadas/servidas y logística del Programa de Alimentación Escolar (PAE), catalogados como no misionales para la IES.
- **Exclusión de Mantenimiento Locativo e Industrial/Aviación:** Descarte automático de contratos de mantenimiento a todo costo de infraestructura física/sedes, así como mantenimiento de maquinaria pesada o equipos de aviación.
- **Recomendación Inteligente de Aliados para Convenios (`determine_convenio_partner`):** Integración de motor de inferencia que asigna automáticamente la tipología de aliada sugerida en el boletín HTML (`IPS / Entidad del Sector Salud`, `Fundación Social`, `Software House`, `Universidad Aliada`) para todos los procesos clasificados bajo la modalidad CONVENIO / ALIANZA.
- **Validación y Despacho SMTP Real:** Ejecución de pruebas de filtrado sobre 20 procesos activos reales, generación de boletín HTML con insignias de alianza y despacho exitoso vía SMTP.

### Versión v4.7.0 (Filtro Estricto de Alineación Misional CETO y Purga de Falsos Positivos de Entidades / Telecomunicaciones / Datacenter / Ayudas Técnicas) - 09 de Octubre de 2026
- **Depuración de Ruido Institucional:** Eliminación sistemática de patrones de entidades públicas ("Secretaría de Educación", "Ministerio de Educación", "Instituciones Educativas", etc.) para evitar que nombres organizacionales activen gatillos de búsqueda.
- **Exclusiones Sectoriales Absolutas:** Incorporación explícita de Telecomunicaciones/Conectividad, Infraestructura Hardware IT/Datacenter/Hiperconvergencia y Dispositivos de Asistencia Personal / Ayudas Técnicas / Discapacidad.
- **Obligatoriedad de Coincidencia Misional CETO (`matches_kw` obligatorio):** Se eliminó la aprobación por palabra suelta aislada. Toda convocatoria reportada DEBE pertenecer explícitamente a la oferta académica y licencias habilitadas de la CETO (Licenciatura Educación Infantil, SST e Higiene Industrial, Administración de Empresas, Derecho, Ingeniería de Software o Gerencia de Proyectos).

### Versión v4.6.0 (Regla 16: Escaneo Obligatorio del Título por Palabras Clave + Ingesta SODA Insensible a Caso/Tildes) - 08 de Octubre de 2026
- **Implementación Regla 16:** Ingesta y escaneo obligatorio de `nombre_del_procedimiento` (título) y `descripci_n_del_procedimiento` (objeto) para las 16 palabras clave solicitadas (capacitación, educación, formación, virtualidad, curso, seminario, diplomado, PIC, Beca, etc.).
- **Optimizador SoQL:** Consultas con `upper()` y raíces des-acentuadas (`CAPACITACI`, `FORMACI`, `EDUCACI`, `VIRTUALIDAD`, etc.) que multiplican la captura SODA.
- **Paginación y Vigencia:** Ingesta paginada sin truncamiento (`$limit 1000` con `soda_fetch` iterativo) restringida a convocatorias vigentes (`fecha_de_recepcion_de >= hoy`).
- **Auditoría de Palabras Clave:** Generación automática de `auditoria_palabras_clave_titulo.json` en cada ciclo con el dictamen y motivo de descarte exacto de cada proceso que contenga palabras clave.

### Versión v4.4.2 (Evaluación Dual de Indicadores RUP: Pliego PDF vs Dinámicos + Botón de Acceso Directo al Expediente) - 23 de Septiembre de 2026
- **Análisis de Seguridad WAF SECOP II (Vortal Anti-Bot):** Documentación técnica de la discrepancia de navegación. Los navegadores de escritorio humanos (Chrome/Edge) conservan cookies de sesión activas (`PublicSessionCookie`, `ROUTEID`) y firmas TLS humanas que evitan el reto de reCAPTCHA. Los entornos de scraping automatizado (Playwright/Headless Chromium) emiten `navigator.webdriver = true` y carecen de huella de interacción, lo que provoca la redirección 302 hacia `/Public/Common/GoogleReCaptcha/Index`.
- **Arquitectura de Evaluación en 2 Capas:**
  - **Capa 1 (`🟢 📄 Extraído del Pliego PDF`):** Extracción de texto con `pdfplumber` y expresiones regulares cuando el PDF es accesible.
  - **Capa 2 (`🟡 📊 Exigencias Pliego Calculadas Dinámicamente según Cuantía Oficial`):** Cálculo de requerimientos habilitantes normativos basados en el presupuesto oficial ($CT \ge 10\%\text{ Presupuesto}$, $Liq \ge 1.10/1.20$, $End \le 70\%$) cuando la descarga de PDF es bloqueada por el WAF.
- **Transparencia y Trazabilidad Garantizada (Columna 7 del Boletín):** Separación visual de la columna de indicadores financieros desglosando la comparación 1 a 1 entre Pliego y CETO ($Liq=0.66$, $End=50\%$, $CT=-\$855.2\text{M COP}$).
- **Enlace de Acceso Inmediato sin CAPTCHA (Columna 8 del Boletín):** Inclusión del botón directo `📁 Ver Pliego / Expediente →` que redirige directamente al expediente de SECOP II en el navegador local habitual del usuario, permitiendo la apertura o descarga del pliego oficial firmado en 1 clic sin retos de verificación.

### Versión v4.4.0 (Módulo Extractor de Pliegos SECOP II & Validador 1 a 1 de Indicadores Financieros) - 23 de Septiembre de 2026
- **Scraper de Documentación del Proceso (Playwright Chromium Headless):** Implementación de navegación automatizada en headless browser para ingresar a la pestaña "Documentos del Proceso" en SECOP II y descargar los archivos PDF del Pliego de Condiciones.
- **Extracción de Texto e Indicadores Financieros (pdfplumber + Regex):** Módulo de análisis de texto en PDF para detectar requerimientos habilitantes (Índice de Liquidez, Índice de Endeudamiento, Cobertura de Intereses, ROA, ROE, Capital de Trabajo y K de Contratación).
- **Motor de Comparación 1 a 1 contra RUP CETO:** Evaluación matemática detallada entre cada indicador exigido por el pliego y la capacidad RUP de la institución.
- **Forzado Automático de Estrategia CONVENIO:** Si el pliego exige un indicador financiero que CETO no cumple (ej. Liquidez >= 1.20 o Capital de Trabajo >= $0 COP dado el CT negativo de CETO de -$855.2M COP), el agente conmuta de forma obligatoria la estrategia a **CONVENIO / ALIANZA**.
- **Visualización 1 a 1 en el Boletín HTML:** Se incorporó un bloque visual dentro de la Matriz del Boletín Diario que detalla el estado exacto de cada indicador (ej. "🔴 Capital de Trabajo: Pliego (>= $0 COP) vs CETO (-$855,270,178 COP) -> NO CUMPLE").

### Versión v4.3.5 (Arquitectura Nube Anti-Congestión: Multi-Trigger Mesh + Webhook API Dispatch 7:00 AM Bogotá) - 22 de Septiembre de 2026
- **Malla de Disparadores Nube en Minutos No Redondos (Multi-Trigger Mesh):** Para eliminar la dependencia de colas de GitHub Actions en horas punta (12:00 UTC / 7:00 AM Bogotá), se configuró una rejilla de crons en minutos no redondos (`12:03`, `12:08`, `12:13`, `12:18`, `12:23`, `12:28`, `12:33`, `12:38`, `12:43`, `12:48` UTC = `7:03`, `7:08`, `7:13`, `7:18`, `7:23`, `7:28`, `7:33`, `7:38` AM Bogotá) en `.github/workflows/secop_agent_cloud.yml`.
- **Soporte `repository_dispatch` (API HTTP Instantánea):** Se validó el endpoint HTTP para integración con Cron-Job.org vía `POST https://api.github.com/repos/pedronoriega-eng/secop2-agente-ceto/dispatches` con payload `{"event_type": "trigger_secop_agent"}` y cabecera `Authorization: Bearer <GITHUB_TOKEN>`.
- **Despacho Resiliente y Bloqueo de Duplicación:** El primer runner que ejecute a partir de las 7:00 AM despacha el Consolidado Diario e inscribe `OK_DESPACHADO_SMTP_REAL` en `audit_logs.json`, garantizando que los disparadores subsiguientes omitan re-envíos.

- **Desactivación Total de Tareas Locales (0% Local):** Confirmación y eliminación de cualquier tarea programada local en Windows por directiva explícita. El agente opera de manera 100% autónoma e independiente en la nube (GitHub Actions).
- **Multi-Trigger de Disparo en Nube:** Para mitigar la congestión de colas de GitHub Actions de los lunes en la mañana (12:00 UTC / 7:00 AM Bogotá), se agregaron múltiples disparadores cron suplementarios (`12:07`, `12:17`, `12:27`, `12:37 UTC`) en `.github/workflows/secop_agent_cloud.yml`.
- **Despacho Garantizado:** El primer disparador que se ejecute envía el Consolidado Diario y bloquea la duplicación mediante `audit_logs.json`.

### Versión v4.3.3 (Desvinculación Total de Hardware Local y Optimización Cron Cloud 24/7) - 19 de Septiembre de 2026

- **Eliminación Definitiva de Tarea Local Windows:** Se desregistró y eliminó completamente la tarea programada `SECOP2_CETO_MAPE_K_Agent` del Programador de Tareas de Windows. Se diagnosticó que la opción `StartWhenAvailable` forzaba la ejecución en la PC local cada vez que el equipo se encendía, causando duplicación local del correo.
- **Optimización de Minuto Cron en GitHub Actions:** Se ajustó la expresión cron en `.github/workflows/secop_agent_cloud.yml` a `7 * * * *` (minuto 7 de cada hora UTC), evitando la congestión global de GitHub Actions del minuto 0.
- **Corrección de Lógica de Detección Automática:** Se ajustó `agent_secop_mapek.py` para asegurar que el consolidado diario solo se despache una única vez por día, respetando la bitácora unificada de auditoría.

### Versión v4.3.2 (Blindaje Cloud 24/7 y Zona Horaria Bogotá)
- **Modo Resiliente 7:00 AM en GitHub Actions:** Si la ejecución del cron en GitHub Actions sufre retardos por colas de la plataforma en la nube, el agente verifica la bitácora `audit_logs.json` y fuerza automáticamente el despacho del Consolidado Diario al primer momento disponible.
- **Estandarización de Zona Horaria UTC-5:** Se unificaron todas las estampas de tiempo en el código a la hora local de Bogotá (`America/Bogota` UTC-5), garantizando cero conflictos entre servidores Linux en la nube y tiempo local.


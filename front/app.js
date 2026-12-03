const API = (window.SONRISA_CONFIG && window.SONRISA_CONFIG.apiBase) || "";

const sedeSelect = document.getElementById("sede");
const formAtencion = document.getElementById("form-atencion");
const estadoRegistro = document.getElementById("registro-estado");
const formBusqueda = document.getElementById("form-busqueda");
const resultado = document.getElementById("historia-resultado");
const apiInfo = document.getElementById("api-info");

if (apiInfo) {
  apiInfo.textContent = API ? "API: " + API : "API no configurada";
}

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById("panel-" + tab.dataset.panel).classList.add("active");
  });
});

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || "Error " + res.status);
  }
  return data;
}

function mensaje(texto, tipo) {
  estadoRegistro.textContent = texto;
  estadoRegistro.className = "estado " + tipo;
}

async function cargarSedes() {
  try {
    const data = await api("/sedes");
    sedeSelect.innerHTML = "";
    (data.sedes || []).forEach((sede) => {
      const option = document.createElement("option");
      option.value = sede.id;
      option.textContent = sede.nombre;
      sedeSelect.appendChild(option);
    });
    if (!sedeSelect.options.length) {
      sedeSelect.innerHTML = '<option value="">Sin sedes</option>';
    }
  } catch (err) {
    sedeSelect.innerHTML = '<option value="">Error al cargar sedes</option>';
    mensaje("No se pudieron cargar las sedes: " + err.message, "error");
  }
}

function escapar(valor) {
  return String(valor == null ? "" : valor).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function formatearFecha(valor) {
  if (!valor) return "";
  const fecha = new Date(String(valor).replace(" ", "T"));
  if (Number.isNaN(fecha.getTime())) return String(valor);
  return fecha.toLocaleString("es-PE", { dateStyle: "medium", timeStyle: "short" });
}

formAtencion.addEventListener("submit", async (event) => {
  event.preventDefault();
  const boton = formAtencion.querySelector("button[type=submit]");
  const datos = Object.fromEntries(new FormData(formAtencion).entries());
  datos.sede_id = Number(sedeSelect.value || 0);

  if (!datos.sede_id) {
    mensaje("Selecciona una sede valida.", "error");
    return;
  }
  if (!/^\d{8}$/.test(datos.dni)) {
    mensaje("El DNI debe tener 8 digitos.", "error");
    return;
  }

  boton.disabled = true;
  mensaje("Registrando...", "");
  try {
    const data = await api("/atenciones", { method: "POST", body: JSON.stringify(datos) });
    mensaje("Atencion #" + data.atencion_id + " registrada en " + data.sede + ".", "ok");
    formAtencion.reset();
    const sedeActual = sedeSelect.value;
    await cargarSedes();
    sedeSelect.value = sedeActual;
  } catch (err) {
    mensaje("No se pudo registrar: " + err.message, "error");
  } finally {
    boton.disabled = false;
  }
});

formBusqueda.addEventListener("submit", async (event) => {
  event.preventDefault();
  const dni = new FormData(formBusqueda).get("dni").trim();
  if (!/^\d{8}$/.test(dni)) {
    resultado.innerHTML = '<p class="vacio">Ingresa un DNI de 8 digitos.</p>';
    return;
  }

  resultado.innerHTML = '<p class="hint">Buscando historia clinica...</p>';
  try {
    const data = await api("/pacientes/" + encodeURIComponent(dni) + "/historia");
    const atenciones = data.atenciones || [];
    const filas = atenciones.length
      ? atenciones.map((a) => `
          <li>
            <div class="fecha">${escapar(formatearFecha(a.fecha))} &middot; <span class="etiqueta">${escapar(a.sede)}</span></div>
            <div class="motivo">${escapar(a.motivo)}</div>
            <div class="detalle">Diagnostico: ${escapar(a.diagnostico)}${a.tratamiento ? " &middot; Tratamiento: " + escapar(a.tratamiento) : ""}</div>
          </li>`).join("")
      : '<li><div class="vacio">El paciente no tiene atenciones registradas.</div></li>';

    resultado.innerHTML = `
      <div class="paciente">
        <strong>${escapar(data.nombres)} ${escapar(data.apellidos)}</strong>
        <span>DNI ${escapar(data.dni)}</span>
        <span>${atenciones.length} atencion(es)</span>
      </div>
      <ul class="timeline">${filas}</ul>`;
  } catch (err) {
    resultado.innerHTML = '<p class="vacio">' + escapar(err.message) + "</p>";
  }
});

cargarSedes();

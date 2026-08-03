// Client API — interface Admin (parle à l'admin-service, port 8003)
const API_BASE = "http://localhost:8001";

const TokenStore = {
    getAccess: () => localStorage.getItem("zando_admin_access"),
    getRefresh: () => localStorage.getItem("zando_admin_refresh"),
    save(access, refresh) {
        localStorage.setItem("zando_admin_access", access);
        if (refresh) localStorage.setItem("zando_admin_refresh", refresh);
    },
    clear() {
        localStorage.removeItem("zando_admin_access");
        localStorage.removeItem("zando_admin_refresh");
    },
};

async function apiFetch(path, options = {}, retry = true) {
    const headers = options.headers || {};
    const access = TokenStore.getAccess();
    if (access) headers["Authorization"] = `Bearer ${access}`;
    if (options.body && !(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }

    const res = await fetch(`${API_BASE}${path}`, { ...options, headers });

    if (res.status === 401 && retry && TokenStore.getRefresh()) {
        const refreshed = await tryRefresh();
        if (refreshed) return apiFetch(path, options, false);
    }

    if (!res.ok) {
        let detail = "Une erreur est survenue";
        try {
            const data = await res.json();
            detail = data.detail || detail;
        } catch (_) {}
        throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    }

    if (res.status === 204) return null;
    return res.json();
}

async function tryRefresh() {
    try {
        const res = await fetch(`${API_BASE}/auth/refresh`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh_token: TokenStore.getRefresh() }),
        });
        if (!res.ok) throw new Error();
        const data = await res.json();
        TokenStore.save(data.access_token, data.refresh_token);
        return true;
    } catch (_) {
        TokenStore.clear();
        return false;
    }
}

// --- Auth (pas d'auto-inscription pour l'admin) ---
const Auth = {
    async login(email, password) {
        const data = await apiFetch("/auth/login", {
            method: "POST",
            body: JSON.stringify({ email, password }),
        });
        TokenStore.save(data.access_token, data.refresh_token);
        return data;
    },
    logout() { TokenStore.clear(); },
    isLoggedIn: () => !!TokenStore.getAccess(),
    me: () => apiFetch("/auth/me"),
};

function requireAuth() {
    if (!Auth.isLoggedIn()) window.location.href = "login.html";
}

// --- Dashboard ---
const AdminDashboard = {
    resume: () => apiFetch("/dashboard/resume"),
    vendeurs: () => apiFetch("/dashboard/vendeurs"),
    clients: () => apiFetch("/dashboard/clients"),
};

// --- Finance ---
const Finance = {
    gmv: (params = {}) => apiFetch(`/finance/gmv${qs(params)}`),
    benefice: (params = {}) => apiFetch(`/finance/benefice${qs(params)}`),
    resumeFinancier: () => apiFetch("/finance/resume-financier"),
};

function qs(params) {
    const clean = Object.fromEntries(Object.entries(params).filter(([, v]) => v));
    const s = new URLSearchParams(clean).toString();
    return s ? `?${s}` : "";
}

// --- Modération ---
const Moderation = {
    activerBoutique: (id) => apiFetch(`/moderation/boutiques/${id}/activer`, { method: "PUT" }),
    suspendreBoutique: (id) => apiFetch(`/moderation/boutiques/${id}/suspendre`, { method: "PUT" }),
    produits: () => apiFetch("/moderation/produits"),
    archiverProduit: (id) => apiFetch(`/moderation/produits/${id}/archiver`, { method: "PUT" }),
};

function formatPrix(v) {
    return new Intl.NumberFormat("fr-FR").format(v) + " XAF";
}

function showAlert(containerId, message, type = "error") {
    const el = document.getElementById(containerId);
    if (!el) return;
    el.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
}

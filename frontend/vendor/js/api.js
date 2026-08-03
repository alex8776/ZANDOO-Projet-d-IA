// Client API — interface Vendeur (parle au vendor-service, port 8002)
const API_BASE = "http://localhost:5500";

const TokenStore = {
    getAccess: () => localStorage.getItem("zando_vendor_access"),
    getRefresh: () => localStorage.getItem("zando_vendor_refresh"),
    save(access, refresh) {
        localStorage.setItem("zando_vendor_access", access);
        if (refresh) localStorage.setItem("zando_vendor_refresh", refresh);
    },
    clear() {
        localStorage.removeItem("zando_vendor_access");
        localStorage.removeItem("zando_vendor_refresh");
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

// --- Auth ---
const Auth = {
    async register(payload) {
        return apiFetch("/auth/register", { method: "POST", body: JSON.stringify(payload) });
    },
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

// --- Boutique ---
const Shop = {
    get: () => apiFetch("/boutique"),
    create: (payload) => apiFetch("/boutique", { method: "POST", body: JSON.stringify(payload) }),
    update: (payload) => apiFetch("/boutique", { method: "PUT", body: JSON.stringify(payload) }),
};

// --- Dashboard ---
const Dashboard = {
    resume: () => apiFetch("/dashboard/resume"),
    produits: () => apiFetch("/dashboard/produits"),
    ajouterProduit: (payload) => apiFetch("/dashboard/produits", { method: "POST", body: JSON.stringify(payload) }),
    modifierProduit: (id, payload) => apiFetch(`/dashboard/produits/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
    supprimerProduit: (id) => apiFetch(`/dashboard/produits/${id}`, { method: "DELETE" }),
    ventes: () => apiFetch("/dashboard/ventes"),
    demanderRetrait: (payload) => apiFetch("/dashboard/retraits", { method: "POST", body: JSON.stringify(payload) }),
    retraits: () => apiFetch("/dashboard/retraits"),
};

function formatPrix(v) {
    return new Intl.NumberFormat("fr-FR").format(v) + " XAF";
}

function showAlert(containerId, message, type = "error") {
    const el = document.getElementById(containerId);
    if (!el) return;
    el.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
}

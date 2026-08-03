// Client API — interface Client (parle au client-service, port 8001)
const API_BASE = "http://localhost:8000";

const TokenStore = {
    getAccess: () => localStorage.getItem("zando_client_access"),
    getRefresh: () => localStorage.getItem("zando_client_refresh"),
    save(access, refresh) {
        localStorage.setItem("zando_client_access", access);
        if (refresh) localStorage.setItem("zando_client_refresh", refresh);
    },
    clear() {
        localStorage.removeItem("zando_client_access");
        localStorage.removeItem("zando_client_refresh");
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
    async logout() {
        try {
            await apiFetch("/auth/logout", {
                method: "POST",
                body: JSON.stringify({ refresh_token: TokenStore.getRefresh() }),
            });
        } catch (_) {}
        TokenStore.clear();
    },
    isLoggedIn: () => !!TokenStore.getAccess(),
    me: () => apiFetch("/auth/me"),
};

function requireAuth() {
    if (!Auth.isLoggedIn()) window.location.href = "login.html";
}

// --- Profil ---
const Profile = {
    get: () => apiFetch("/profile"),
    update: (payload) => apiFetch("/profile", { method: "PUT", body: JSON.stringify(payload) }),
};

// --- Marketplace ---
const Marketplace = {
    categories: () => apiFetch("/marketplace/categories"),
    produits: (params = {}) => {
        const qs = new URLSearchParams(params).toString();
        return apiFetch(`/marketplace/produits${qs ? "?" + qs : ""}`);
    },
    produit: (id) => apiFetch(`/marketplace/produits/${id}`),
};

// --- Panier ---
const Cart = {
    get: () => apiFetch("/panier"),
    add: (produit_id, quantite = 1) =>
        apiFetch("/panier/items", { method: "POST", body: JSON.stringify({ produit_id, quantite }) }),
    update: (itemId, quantite) =>
        apiFetch(`/panier/items/${itemId}`, { method: "PUT", body: JSON.stringify({ quantite }) }),
    remove: (itemId) => apiFetch(`/panier/items/${itemId}`, { method: "DELETE" }),
};

// --- Commandes ---
const Orders = {
    create: (payload) => apiFetch("/commandes", { method: "POST", body: JSON.stringify(payload) }),
    list: () => apiFetch("/commandes"),
    get: (id) => apiFetch(`/commandes/${id}`),
};

function formatPrix(v) {
    return new Intl.NumberFormat("fr-FR").format(v) + " XAF";
}

function showAlert(containerId, message, type = "error") {
    const el = document.getElementById(containerId);
    if (!el) return;
    el.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
}

// --- Recommandations ---
const Recommendations = {
    pourMoi: (limite = 10) => apiFetch(`/recommandations?limite=${limite}`),
    similaires: (produitId, limite = 8) => apiFetch(`/marketplace/produits/${produitId}/similaires?limite=${limite}`),
    logVue: (produitId) => apiFetch(`/marketplace/produits/${produitId}/vue`, { method: "POST" }).catch(() => {}),
};
/* Smart Canteen - shared JavaScript (toasts, sidebar, cart, forms) */
(function () {
    "use strict";
    const csrf = () => (document.querySelector('meta[name="csrf-token"]') || {}).content || "";
    const inr = (n) => "₹" + Number(n).toLocaleString("en-IN", { minimumFractionDigits: Number.isInteger(+n) ? 0 : 2, maximumFractionDigits: 2 });
    window.SC = { csrf, inr };

    /* ---------- toasts ---------- */
    function toast(message, type) {
        const stack = document.getElementById("toastStack");
        if (!stack) return;
        const icons = { success: "fa-circle-check", danger: "fa-circle-exclamation", warning: "fa-triangle-exclamation", info: "fa-circle-info" };
        type = icons[type] ? type : "info";
        const el = document.createElement("div");
        el.className = "toast-x " + type;
        el.setAttribute("role", type === "danger" ? "alert" : "status");
        el.innerHTML = '<i class="fa-solid ' + icons[type] + '"></i><div class="msg"></div><button aria-label="Dismiss">&times;</button>';
        el.querySelector(".msg").textContent = message;
        const close = () => { el.classList.add("leaving"); setTimeout(() => el.remove(), 260); };
        el.querySelector("button").addEventListener("click", close);
        stack.appendChild(el);
        setTimeout(close, type === "danger" ? 7000 : 4500);
    }
    window.SC.toast = toast;
    try {
        const data = JSON.parse(document.getElementById("flash-data").textContent || "[]");
        data.forEach(([cat, msg]) => toast(msg, cat));
    } catch (e) { /* no flash messages */ }

    /* ---------- sidebar (mobile) ---------- */
    const sidebar = document.getElementById("sidebar"), backdrop = document.getElementById("sidebarBackdrop"), menuBtn = document.getElementById("menuBtn");
    const setSidebar = (open) => { sidebar && sidebar.classList.toggle("open", open); backdrop && backdrop.classList.toggle("show", open); };
    menuBtn && menuBtn.addEventListener("click", () => setSidebar(!sidebar.classList.contains("open")));
    backdrop && backdrop.addEventListener("click", () => setSidebar(false));

    /* ---------- confirm dialogs on destructive forms ---------- */
    document.addEventListener("submit", (e) => {
        const msg = e.target.dataset && e.target.dataset.confirm;
        if (msg && !window.confirm(msg)) e.preventDefault();
    });

    /* ---------- live table filter ---------- */
    document.querySelectorAll("[data-live-search]").forEach((input) => {
        input.addEventListener("input", () => {
            const q = input.value.toLowerCase();
            document.querySelectorAll(input.dataset.liveSearch + " tbody tr").forEach((tr) => {
                tr.style.display = tr.textContent.toLowerCase().includes(q) ? "" : "none";
            });
        });
    });

    /* ---------- cart badge helpers ---------- */
    function setCartCount(n) {
        document.querySelectorAll(".cart-count").forEach((b) => { b.textContent = n; b.dataset.count = n; });
        document.querySelectorAll(".cart-count-side").forEach((b) => { b.textContent = n; b.dataset.count = n; b.hidden = !n; });
    }
    async function post(url, body) {
        const res = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf(), "X-Requested-With": "fetch" },
            body: JSON.stringify(body || {}),
        });
        let data = {};
        try { data = await res.json(); } catch (e) { data = { ok: false, message: "Something went wrong. Please try again." }; }
        if (!res.ok && data.ok !== false) data.ok = false;
        return data;
    }
    window.SC.post = post;

    /* ---------- menu: add / stepper ---------- */
    const bar = document.getElementById("cartBar");
    function updateBar(data) {
        setCartCount(data.cart_count);
        if (!bar) return;
        bar.classList.toggle("show", data.cart_count > 0);
        const c = bar.querySelector("[data-bar-count]"), t = bar.querySelector("[data-bar-total]");
        if (c) c.textContent = data.cart_count + (data.cart_count === 1 ? " item" : " items");
        if (t) t.textContent = inr(data.subtotal) + " + GST";
    }
    document.addEventListener("click", async (e) => {
        const addBtn = e.target.closest("[data-add]");
        const stepBtn = e.target.closest(".food-card [data-step]");
        if (!addBtn && !stepBtn) return;
        const card = e.target.closest(".food-card");
        const id = card.dataset.foodId;
        const qtyBox = card.querySelector(".qty"), add = card.querySelector(".add-btn");
        const n = qtyBox.querySelector(".n");
        let data;
        if (addBtn) {
            addBtn.disabled = true;
            data = await post("/cart/add", { food_id: id, quantity: 1 });
            addBtn.disabled = false;
        } else {
            qtyBox.querySelectorAll("button").forEach((b) => (b.disabled = true));
            data = await post("/cart/update", { food_id: id, quantity: parseInt(n.textContent, 10) + parseInt(stepBtn.dataset.step, 10) });
            qtyBox.querySelectorAll("button").forEach((b) => (b.disabled = false));
        }
        if (!data.ok) {
            if (data.redirect) {
                toast(data.message, "warning");
                setTimeout(() => { window.location.href = data.redirect; }, 1200);
                return;
            }
            return toast(data.message || "Could not update the cart.", "danger");
        }
        n.textContent = data.item_qty;
        qtyBox.hidden = data.item_qty < 1;
        add.hidden = data.item_qty >= 1;
        if (addBtn) toast(data.message, "success");
        updateBar(data);
    });

    /* ---------- cart page ---------- */
    const cartPage = document.getElementById("cartPage");
    if (cartPage) {
        const refresh = (data) => {
            setCartCount(data.cart_count);
            const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = inr(v); };
            set("sumSubtotal", data.subtotal); set("sumTax", data.tax); set("sumTotal", data.total);
            if (data.cart_count === 0) location.reload();
        };
        cartPage.addEventListener("click", async (e) => {
            const step = e.target.closest("[data-step]"), rm = e.target.closest("[data-remove]");
            const line = e.target.closest(".cart-line");
            if (!line) return;
            if (rm) {
                const data = await post("/cart/remove", { food_id: line.dataset.foodId });
                if (data.ok) { line.remove(); refresh(data); toast("Item removed.", "info"); }
            } else if (step) {
                const n = line.querySelector(".n");
                const target = parseInt(n.textContent, 10) + parseInt(step.dataset.step, 10);
                if (target < 1) return;
                const data = await post("/cart/update", { food_id: line.dataset.foodId, quantity: target });
                if (!data.ok) return toast(data.message || "Could not update.", "danger");
                n.textContent = data.item_qty;
                line.querySelector(".line-total").textContent = inr(data.line_total);
                refresh(data);
            }
        });
    }

    /* ---------- password strength + match ---------- */
    document.querySelectorAll("[data-pw-meter]").forEach((input) => {
        const meter = document.querySelector(input.dataset.pwMeter + " span");
        input.addEventListener("input", () => {
            const v = input.value;
            let s = 0;
            if (v.length >= 6) s++; if (/[A-Za-z]/.test(v) && /\d/.test(v)) s++; if (v.length >= 10) s++; if (/[^A-Za-z0-9]/.test(v)) s++;
            meter.style.width = (s * 25) + "%";
            meter.style.background = ["#D4402B", "#D4402B", "#F4A51C", "#1F8A55", "#1F8A55"][s];
        });
    });
    document.querySelectorAll("form[data-match]").forEach((form) => {
        form.addEventListener("submit", (e) => {
            const [a, b] = form.dataset.match.split(",").map((n) => form.elements[n]);
            if (a.value !== b.value) { e.preventDefault(); toast("The two passwords do not match.", "danger"); b.focus(); }
        });
    });

    /* ---------- fill demo credentials ---------- */
    document.querySelectorAll("[data-fill-user]").forEach((btn) => btn.addEventListener("click", () => {
        document.getElementById("username").value = btn.dataset.fillUser;
        document.getElementById("password").value = btn.dataset.fillPass;
    }));

    /* ---------- image preview (food form) ---------- */
    const imgInput = document.getElementById("imageInput"), imgPrev = document.getElementById("imagePreview");
    if (imgInput && imgPrev) imgInput.addEventListener("change", () => {
        const f = imgInput.files[0];
        if (f) imgPrev.src = URL.createObjectURL(f);
    });

    /* ---------- auto-refresh (admin orders) ---------- */
    const auto = document.getElementById("autoRefresh");
    if (auto) {
        let timer = null;
        const apply = () => {
            clearInterval(timer);
            if (auto.checked) timer = setInterval(() => { if (!document.hidden) location.reload(); }, 20000);
            localStorage.setItem("sc-auto-refresh", auto.checked ? "1" : "0");
        };
        auto.checked = localStorage.getItem("sc-auto-refresh") === "1";
        auto.addEventListener("change", apply); apply();
    }
})();

// Michael Angel — small progressive enhancements. Everything works without JS too.
(() => {
  // Mobile menu
  const toggle = document.querySelector("[data-menu-toggle]");
  const menu = document.querySelector("[data-menu]");
  if (toggle && menu) {
    toggle.addEventListener("click", () => {
      const open = menu.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && menu.classList.contains("is-open")) {
        menu.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
        toggle.focus();
      }
    });
  }

  // Auto-submit filter and cart-quantity forms
  document.querySelectorAll("form[data-autosubmit]").forEach((form) => {
    let t;
    form.addEventListener("change", () => { clearTimeout(t); t = setTimeout(() => form.requestSubmit(), 250); });
  });

  // Quantity +/- buttons
  document.querySelectorAll("[data-qty]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = btn.parentElement.querySelector("input");
      const min = Number(input.min || 0), max = Number(input.max || 99);
      input.value = Math.min(max, Math.max(min, (Number(input.value) || 0) + Number(btn.dataset.qty)));
      input.dispatchEvent(new Event("change", { bubbles: true }));
    });
  });

  // Product gallery thumbnails
  document.querySelectorAll("[data-gallery]").forEach((g) => {
    const main = g.querySelector("[data-gallery-main]");
    g.querySelectorAll(".gallery__thumb").forEach((thumb) => {
      thumb.addEventListener("click", () => {
        if (main) main.src = thumb.dataset.src;
        g.querySelectorAll(".gallery__thumb").forEach((t) => t.classList.toggle("is-active", t === thumb));
      });
    });
  });

  // Variant price switch + add to cart without reload
  const buy = document.querySelector("form[data-add-to-cart]");
  if (buy) {
    const priceEl = buy.querySelector("[data-price]");
    buy.querySelectorAll("input[name=variant]").forEach((r) => {
      r.addEventListener("change", () => {
        if (priceEl && r.dataset.price) priceEl.firstChild.textContent = r.dataset.price + " ";
      });
    });

    buy.addEventListener("submit", async (e) => {
      if (!window.fetch) return;
      e.preventDefault();
      const btn = buy.querySelector("button[type=submit]");
      btn.disabled = true;
      try {
        const res = await fetch(buy.action, {
          method: "POST", body: new FormData(buy), headers: { "X-Requested-With": "fetch" },
        });
        const data = await res.json();
        if (!data.ok) throw new Error(data.error || "error");
        const counter = document.querySelector("[data-cart-count]");
        if (counter) {
          counter.textContent = data.count;
          counter.hidden = false;
          const link = counter.closest(".cart-link");
          link.classList.remove("is-bumped"); void link.offsetWidth; link.classList.add("is-bumped");
        }
        buy.querySelector("[data-added]").hidden = false;
      } catch (err) {
        buy.submit();  // fall back to a normal POST so the server shows the message
      } finally {
        btn.disabled = false;
      }
    });
  }
})();

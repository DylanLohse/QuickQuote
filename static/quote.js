/*
 * quote.js - Presentation-tier JavaScript for the New Quote form.
 *
 * 1. Client-side validation: catches mistakes BEFORE the form is sent.
 *    (The server validates again, because anyone can bypass JavaScript.)
 * 2. Live estimate: sends the numbers to OUR Flask route /api/estimate
 *    and shows the result. JavaScript never calls an outside service.
 */
 
(function () {
    const form = document.getElementById("quote-form");
    if (!form) return;
 
    const errorList = document.getElementById("client-errors");
    const previewBody = document.getElementById("preview-body");
    const previewEmpty = document.getElementById("preview-empty");
 
    // Rules mirror calculator.py so users get the same messages instantly
    const NUMBER_RULES = [
        { id: "room_length", label: "Room length", min: 1, max: 200 },
        { id: "room_width", label: "Room width", min: 1, max: 200 },
        { id: "wall_height", label: "Wall height", min: 6, max: 30 },
        { id: "num_doors", label: "Number of doors", min: 0, max: 20, whole: true },
        { id: "num_windows", label: "Number of windows", min: 0, max: 50, whole: true },
        { id: "coats", label: "Coats", min: 1, max: 4, whole: true },
    ];
 
    function validate() {
        const errors = [];
        form.querySelectorAll(".invalid").forEach(el => el.classList.remove("invalid"));
 
        const name = form.customer_name.value.trim();
        if (!name) {
            errors.push("Customer name is required.");
            form.customer_name.classList.add("invalid");
        }
 
        const email = form.customer_email.value.trim();
        if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            errors.push("Customer email doesn't look like a valid address.");
            form.customer_email.classList.add("invalid");
        }
 
        NUMBER_RULES.forEach(rule => {
            const input = document.getElementById(rule.id);
            const raw = input.value.trim();
            const value = Number(raw);
            let message = null;
            if (raw === "" || Number.isNaN(value)) {
                message = `${rule.label} must be a number.`;
            } else if (rule.whole && !Number.isInteger(value)) {
                message = `${rule.label} must be a whole number.`;
            } else if (value < rule.min || value > rule.max) {
                message = `${rule.label} must be between ${rule.min} and ${rule.max}.`;
            }
            if (message) {
                errors.push(message);
                input.classList.add("invalid");
            }
        });
        return errors;
    }
 
    function showErrors(errors) {
        errorList.innerHTML = "";
        errors.forEach(msg => {
            const li = document.createElement("li");
            li.textContent = msg;          // textContent, not innerHTML, so no HTML injection
            errorList.appendChild(li);
        });
        errorList.hidden = errors.length === 0;
    }
 
    // Stop the submit if anything is wrong
    form.addEventListener("submit", event => {
        const errors = validate();
        if (errors.length) {
            event.preventDefault();
            showErrors(errors);
            errorList.scrollIntoView({ behavior: "smooth", block: "center" });
        }
    });
 
    // ---- Live estimate -------------------------------------------------
    function collectJobData() {
        return {
            room_length: form.room_length.value,
            room_width: form.room_width.value,
            wall_height: form.wall_height.value,
            num_doors: form.num_doors.value,
            num_windows: form.num_windows.value,
            coats: form.coats.value,
            paint_grade: form.paint_grade.value,
            prep_level: form.prep_level.value,
            include_ceiling: form.include_ceiling.checked,
        };
    }
 
    const money = n => n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
 
    async function updatePreview() {
        try {
            const response = await fetch(window.ESTIMATE_URL, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(collectJobData()),
            });
            const result = await response.json();
            if (!result.ok) {
                previewBody.hidden = true;
                previewEmpty.hidden = false;
                return;
            }
            const e = result.estimate;
            const values = {
                paint_area: e.paint_area,
                gallons: e.gallons,
                labor_hours: e.labor_hours,
                materials: money(e.paint_cost + e.supplies_cost),
                labor_cost: money(e.labor_cost),
                total: money(e.total),
            };
            Object.entries(values).forEach(([key, val]) => {
                previewBody.querySelector(`[data-out="${key}"]`).textContent = val;
            });
            previewBody.hidden = false;
            previewEmpty.hidden = true;
        } catch (err) {
            // Preview is a convenience; if it fails, the form still works
            previewEmpty.textContent = "Live preview unavailable. You can still create the quote.";
        }
    }
 
    // Debounce: wait until the user pauses typing before calling the server
    let timer;
    form.querySelectorAll("[data-calc]").forEach(input => {
        input.addEventListener("input", () => {
            clearTimeout(timer);
            timer = setTimeout(updatePreview, 300);
        });
    });
 
    updatePreview();   // show a price right away if the form is pre-filled
})();
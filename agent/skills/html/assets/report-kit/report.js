/* Progressive enhancement. Source HTML remains readable without JavaScript. */
(() => {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const numeric = (value) => {
    if (value === null || value.trim() === "") return null;
    const number = Number(value);
    if (!Number.isFinite(number) || number < 0) throw new Error("Chart values must be finite, non-negative numbers.");
    return number;
  };
  const svgNode = (tag, attrs = {}, text) => {
    const node = document.createElementNS(NS, tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const fmt = (value) => new Intl.NumberFormat("en-GB", { maximumSignificantDigits: 4 }).format(value);

  document.querySelectorAll(".rk").forEach((root, rootIndex) => {
    root.querySelectorAll("[data-rk-tabs]").forEach((container, groupIndex) => {
      const panels = [...container.children].filter((node) => node.hasAttribute("data-rk-panel"));
      if (panels.length < 2) return;
      const nav = document.createElement("div");
      nav.className = "rk-tablist";
      nav.setAttribute("role", "tablist");
      nav.setAttribute("aria-label", container.dataset.rkTabs || "Report views");
      const buttons = panels.map((panel, index) => {
        const id = panel.id || `rk-${rootIndex}-${groupIndex}-${index}`;
        const button = document.createElement("button");
        button.type = "button";
        button.id = `${id}-tab`;
        button.textContent = panel.dataset.rkPanel;
        button.setAttribute("role", "tab");
        button.setAttribute("aria-controls", id);
        panel.id = id;
        panel.setAttribute("role", "tabpanel");
        panel.setAttribute("aria-labelledby", button.id);
        panel.tabIndex = 0;
        button.addEventListener("click", () => select(index));
        button.addEventListener("keydown", (event) => {
          let next;
          if (event.key === "ArrowRight") next = (index + 1) % panels.length;
          if (event.key === "ArrowLeft") next = (index + panels.length - 1) % panels.length;
          if (event.key === "Home") next = 0;
          if (event.key === "End") next = panels.length - 1;
          if (next === undefined) return;
          event.preventDefault();
          select(next);
          buttons[next].focus();
        });
        nav.append(button);
        return button;
      });
      function select(active) {
        panels.forEach((panel, index) => {
          panel.hidden = index !== active;
          buttons[index].setAttribute("aria-selected", String(index === active));
          buttons[index].tabIndex = index === active ? 0 : -1;
        });
      }
      container.prepend(nav);
      select(0);
    });

    root.querySelectorAll("[data-rk-filter]").forEach((input) => {
      const table = [...root.querySelectorAll("table[id]")].find((item) => item.id === input.dataset.rkFilter);
      if (!table || !table.tBodies.length) return;
      const output = document.createElement("output");
      output.setAttribute("aria-live", "polite");
      input.parentElement.after(output);
      const empty = document.createElement("p");
      empty.className = "rk-caption";
      empty.textContent = "No matching rows. Clear the search to show all rows.";
      table.parentElement.after(empty);
      const update = () => {
        const words = input.value.toLocaleLowerCase().trim().split(/\s+/).filter(Boolean);
        const rows = [...table.tBodies[0].rows];
        let visible = 0;
        rows.forEach((row) => {
          const text = row.textContent.toLocaleLowerCase();
          row.hidden = !words.every((word) => text.includes(word));
          if (!row.hidden) visible++;
        });
        output.textContent = `${visible} of ${rows.length} rows`;
        empty.hidden = visible !== 0;
      };
      input.addEventListener("input", update);
      update();
    });

    root.querySelectorAll("table[data-rk-chart]").forEach((table, chartIndex) => {
      try {
        const headers = [...table.tHead.rows[0].cells];
        const rows = [...table.tBodies[0].rows];
        if (!rows.length) throw new Error("Chart has no data rows.");
        const values = rows.map((row) => [...row.cells].slice(1).map((cell) => numeric(cell.getAttribute("data-value"))));
        if (values.some((row) => row.length !== headers.length - 1)) throw new Error("Chart rows and headings do not match.");
        const flat = values.flat().filter((value) => value !== null);
        if (!flat.length) throw new Error("Chart has no numeric values.");
        const observedMax = Math.max(...flat);
        const declaredMax = numeric(table.getAttribute("data-scale-max"));
        if (declaredMax !== null && declaredMax <= 0) throw new Error("Declared scale must be positive.");
        if (declaredMax !== null && declaredMax < observedMax) throw new Error("Declared scale would clip chart values.");
        const max = declaredMax ?? (observedMax > 0 ? observedMax : 1);
        const kind = table.dataset.rkChart;

        if (kind === "bars") {
          table.style.minWidth = `${headers.length * 120}px`;
          rows.forEach((row, i) => [...row.cells].slice(1).forEach((cell, j) => {
            if (values[i][j] === null) return;
            cell.classList.add("rk-bar-cell");
            cell.dataset.series = headers[j + 1].dataset.series || String(j + 1);
            const track = document.createElement("span");
            track.className = "rk-bar-track";
            track.setAttribute("aria-hidden", "true");
            const bar = document.createElement("span");
            bar.className = "rk-bar";
            bar.style.setProperty("--rk-bar-size", `${values[i][j] / max * 100}%`);
            track.append(bar);
            cell.append(track);
          }));
        } else if (kind === "composition") {
          if (headers.length !== 2 || values.some((row) => row[0] === null)) throw new Error("Composition requires one numeric column and no missing values.");
          const sum = values.reduce((total, row) => total + row[0], 0);
          let total = numeric(table.getAttribute("data-total")) ?? sum;
          const tolerance = Number.EPSILON * Math.max(sum, total) * Math.max(8, rows.length * 2);
          if (!Number.isFinite(sum) || !Number.isFinite(total) || total <= 0 || sum - total > tolerance) throw new Error("Composition total must be positive and cover every part.");
          // Sum rounding must not invent a missing part or reject a valid denominator.
          if (Math.abs(total - sum) <= tolerance) total = sum;
          const bar = document.createElement("div");
          bar.className = "rk-composition";
          bar.setAttribute("role", "img");
          const legend = document.createElement("ul");
          legend.className = "rk-legend";
          const labels = [];
          const append = (name, value, series) => {
            const segment = document.createElement("span");
            segment.dataset.series = series;
            segment.style.setProperty("--rk-segment-size", `${value / total * 100}%`);
            segment.title = `${name}: ${fmt(value)} (${fmt(value / total * 100)}%)`;
            labels.push(segment.title);
            bar.append(segment);
            const item = document.createElement("li");
            item.dataset.series = series;
            const swatch = document.createElement("span");
            swatch.className = "rk-swatch";
            swatch.setAttribute("aria-hidden", "true");
            item.append(swatch, segment.title);
            legend.append(item);
          };
          rows.forEach((row, i) => append(row.cells[0].textContent.trim(), values[i][0], row.cells[0].dataset.series || String(i % 6 + 1)));
          if (total > sum) append("Unallocated", total - sum, "neutral");
          bar.setAttribute("aria-label", labels.join("; "));
          table.before(legend, bar);
        } else if (kind === "line") {
          const unit = table.dataset.unit || "";
          const titleId = `rk-line-${rootIndex}-${chartIndex}`;
          const svg = svgNode("svg", { class: "rk-line", role: "img", "aria-labelledby": titleId });
          const legend = document.createElement("ul");
          legend.className = "rk-legend";
          let previousWidth = 0;
          const draw = (force = false) => {
            const width = Math.max(280, Math.min(960, table.parentElement.clientWidth || root.clientWidth));
            if (width === previousWidth && !force) return;
            previousWidth = width;
            const height = 240, left = 55, right = 28, top = 18, bottom = 38;
            const plotWidth = width - left - right, plotHeight = height - top - bottom;
            svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
            svg.replaceChildren();
            legend.replaceChildren();
            svg.append(svgNode("title", { id: titleId }, `${table.caption?.textContent || "Line chart"}. Exact values are in the following table.`));
            for (let tick = 0; tick <= 4; tick++) {
              const y = top + plotHeight * tick / 4;
              svg.append(svgNode("line", { x1: left, y1: y, x2: width - right, y2: y, class: "rk-axis" }));
              svg.append(svgNode("text", { x: left - 8, y: y + 4, "text-anchor": "end" }, fmt(max * (1 - tick / 4))));
            }
            svg.append(svgNode("text", { x: left, y: 10 }, unit));
            const x = (index) => left + (rows.length === 1 ? plotWidth / 2 : plotWidth * index / (rows.length - 1));
            const measure = (node) => node.getComputedTextLength() || node.textContent.length * 6.5;
            const label = (index, anchor) => {
              const full = rows[index].cells[0].textContent.trim();
              const node = svgNode("text", { x: x(index), y: height - 12, "text-anchor": anchor, class: "rk-x-label" }, full);
              svg.append(node);
              const budget = Math.max(24, plotWidth / 2 - 12);
              let shortened = full;
              while (measure(node) > budget && shortened.length > 1) {
                shortened = shortened.slice(0, -1);
                node.textContent = shortened + "…";
              }
              const length = measure(node);
              node.append(svgNode("title", {}, full));
              const start = x(index) - (anchor === "end" ? length : anchor === "middle" ? length / 2 : 0);
              return { node, start, end: start + length };
            };
            const first = label(0, rows.length === 1 ? "middle" : "start");
            if (rows.length > 1) {
              const last = label(rows.length - 1, "end");
              let previousEnd = first.end;
              for (let i = 1; i < rows.length - 1; i++) {
                if (i % Math.ceil(rows.length / 6) !== 0) continue;
                const candidate = label(i, "middle");
                if (candidate.start < previousEnd + 12 || candidate.end > last.start - 12) candidate.node.remove();
                else previousEnd = candidate.end;
              }
            }
            headers.slice(1).forEach((header, j) => {
              const series = header.dataset.series || String(j % 6 + 1);
              const group = svgNode("g", { "data-series": series });
              let path = "";
              let connected = false;
              values.forEach((row, i) => {
                if (row[j] === null) { connected = false; return; }
                const y = top + plotHeight * (1 - row[j] / max);
                path += `${connected ? "L" : "M"}${x(i)},${y} `;
                connected = true;
                const point = svgNode("circle", { cx: x(i), cy: y, r: 3.5, class: "rk-point" });
                point.append(svgNode("title", {}, `${header.textContent}: ${row[j]} ${unit} (${rows[i].cells[0].textContent})`));
                group.append(point);
              });
              group.prepend(svgNode("path", { d: path, class: "rk-series-line", "stroke-dasharray": ["none", "7 3", "2 3", "10 3 2 3", "5 5", "1 4"][j % 6] }));
              svg.append(group);
              const item = document.createElement("li");
              item.dataset.series = series;
              const swatch = document.createElement("span");
              swatch.className = "rk-swatch";
              swatch.setAttribute("aria-hidden", "true");
              item.append(swatch, header.textContent);
              legend.append(item);
            });
          };
          table.before(legend, svg);
          draw();
          if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => draw()).observe(table.parentElement);
          document.fonts.ready.then(() => draw(true));
        } else {
          throw new Error(`Unknown chart type: ${kind}`);
        }
      } catch (error) {
        const note = document.createElement("p");
        note.className = "rk-callout";
        note.dataset.tone = "warning";
        note.textContent = `Chart not drawn: ${error.message} The source table remains available.`;
        table.before(note);
        console.warn(note.textContent);
      }
    });
  });
})();

function render({ model, el }) {
  el.classList.add("experiment-plate-widget");

  const grid = document.createElement("div");
  grid.className = "experiment-plate-grid";
  grid.setAttribute("role", "grid");
  grid.setAttribute("aria-label", "Plate layout well selector");
  el.appendChild(grid);

  let dragging = false;
  let anchor = null;
  let baseSelection = new Set();
  let localSelection = new Set(model.get("selected_wells") || []);

  const rows = () => model.get("rows") || [];
  const columns = () => model.get("columns") || [];

  function cellAtPoint(clientX, clientY) {
    for (const cell of grid.querySelectorAll(".experiment-plate-cell")) {
      const bounds = cell.getBoundingClientRect();
      if (
        clientX >= bounds.left &&
        clientX <= bounds.right &&
        clientY >= bounds.top &&
        clientY <= bounds.bottom
      ) {
        return cell;
      }
    }
    return null;
  }

  function rectangleSelection(start, end) {
    const minRow = Math.min(start.row, end.row);
    const maxRow = Math.max(start.row, end.row);
    const minColumn = Math.min(start.column, end.column);
    const maxColumn = Math.max(start.column, end.column);
    const selected = new Set(baseSelection);
    for (let row = minRow; row <= maxRow; row += 1) {
      for (let column = minColumn; column <= maxColumn; column += 1) {
        selected.add(`${rows()[row]}${columns()[column]}`);
      }
    }
    return selected;
  }

  function paintSelection() {
    for (const cell of grid.querySelectorAll(".experiment-plate-cell")) {
      const selected = localSelection.has(cell.dataset.well);
      cell.classList.toggle("is-selected", selected);
      cell.setAttribute("aria-selected", selected ? "true" : "false");
    }
  }

  function commitSelection() {
    model.set("selected_wells", Array.from(localSelection));
    model.save_changes();
  }

  function beginSelection(event) {
    if (model.get("disabled") || event.button !== 0) {
      return;
    }
    const cell = event.target.closest(".experiment-plate-cell");
    if (!cell) {
      return;
    }
    event.preventDefault();
    const additive = event.metaKey || event.ctrlKey;
    baseSelection = additive
      ? new Set(model.get("selected_wells") || [])
      : new Set();
    anchor = {
      row: Number(cell.dataset.rowIndex),
      column: Number(cell.dataset.columnIndex),
    };
    dragging = true;
    grid.classList.add("is-dragging");
    el.classList.add("is-dragging");
    localSelection = rectangleSelection(anchor, anchor);
    if (additive && baseSelection.has(cell.dataset.well)) {
      localSelection.delete(cell.dataset.well);
    }
    paintSelection();
    cell.focus({ preventScroll: true });
  }

  function continueSelection(event) {
    if (!dragging || anchor === null) {
      return;
    }
    const directCell = event.target?.closest?.(".experiment-plate-cell");
    const cell =
      directCell && grid.contains(directCell)
        ? directCell
        : cellAtPoint(event.clientX, event.clientY);
    if (!cell) {
      return;
    }
    localSelection = rectangleSelection(anchor, {
      row: Number(cell.dataset.rowIndex),
      column: Number(cell.dataset.columnIndex),
    });
    paintSelection();
  }

  function finishSelection() {
    if (!dragging) {
      return;
    }
    dragging = false;
    anchor = null;
    grid.classList.remove("is-dragging");
    el.classList.remove("is-dragging");
    commitSelection();
  }

  function handleHorizontalWheel(event) {
    const maximum = el.scrollWidth - el.clientWidth;
    if (maximum <= 0) {
      return;
    }
    const delta =
      Math.abs(event.deltaX) > Math.abs(event.deltaY)
        ? event.deltaX
        : event.deltaY;
    const next = Math.min(maximum, Math.max(0, el.scrollLeft + delta));
    if (next !== el.scrollLeft) {
      event.preventDefault();
      el.scrollLeft = next;
    }
  }

  function sendKeyboardAction(action, event) {
    event.preventDefault();
    model.set("keyboard_action", {
      action,
      selected_wells: Array.from(localSelection),
      nonce: `${Date.now()}-${Math.random()}`,
    });
    model.save_changes();
  }

  function handleKeyboardShortcut(event) {
    if (!(event.ctrlKey || event.metaKey) || event.altKey) {
      return;
    }
    const key = event.key.toLowerCase();
    if (key === "c") {
      sendKeyboardAction("copy", event);
    } else if (key === "v") {
      sendKeyboardAction("paste", event);
    }
  }

  function rebuildGrid() {
    const currentRows = rows();
    const currentColumns = columns();
    const cells = model.get("cells") || [];
    const byWell = new Map(cells.map((cell) => [cell.well, cell]));
    grid.replaceChildren();
    grid.style.gridTemplateColumns =
      `minmax(2rem, auto) repeat(${currentColumns.length}, minmax(5.25rem, 1fr))`;

    const corner = document.createElement("div");
    corner.className = "experiment-plate-header experiment-plate-corner";
    corner.setAttribute("aria-hidden", "true");
    grid.appendChild(corner);

    currentColumns.forEach((column) => {
      const header = document.createElement("div");
      header.className = "experiment-plate-header";
      header.textContent = String(column);
      header.setAttribute("role", "columnheader");
      grid.appendChild(header);
    });

    currentRows.forEach((row, rowIndex) => {
      const header = document.createElement("div");
      header.className = "experiment-plate-header";
      header.textContent = row;
      header.setAttribute("role", "rowheader");
      grid.appendChild(header);

      currentColumns.forEach((column, columnIndex) => {
        const well = `${row}${column}`;
        const data = byWell.get(well) || { well, text: well, color: null };
        const cell = document.createElement("button");
        cell.type = "button";
        cell.className = "experiment-plate-cell";
        cell.dataset.well = well;
        cell.dataset.rowIndex = String(rowIndex);
        cell.dataset.columnIndex = String(columnIndex);
        cell.setAttribute("role", "gridcell");
        cell.setAttribute("aria-label", data.summary || well);
        cell.disabled = Boolean(model.get("disabled"));
        cell.textContent = data.text || well;
        if (data.color) {
          cell.style.backgroundColor = data.color;
          cell.style.color = "#111827";
        }
        grid.appendChild(cell);
      });
    });
    localSelection = new Set(model.get("selected_wells") || []);
    paintSelection();
  }

  grid.addEventListener("mousedown", beginSelection);
  grid.addEventListener("mouseover", continueSelection);
  window.addEventListener("mousemove", continueSelection);
  window.addEventListener("mouseup", finishSelection);
  grid.addEventListener("keydown", handleKeyboardShortcut);
  el.addEventListener("wheel", handleHorizontalWheel, { passive: false });

  model.on("change:cells", rebuildGrid);
  model.on("change:rows", rebuildGrid);
  model.on("change:columns", rebuildGrid);
  model.on("change:disabled", rebuildGrid);
  model.on("change:selected_wells", () => {
    if (!dragging) {
      localSelection = new Set(model.get("selected_wells") || []);
      paintSelection();
    }
  });

  rebuildGrid();

  return () => {
    window.removeEventListener("mousemove", continueSelection);
    window.removeEventListener("mouseup", finishSelection);
  };
}

export default { render };

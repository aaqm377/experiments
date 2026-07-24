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
    const target = document.elementFromPoint(clientX, clientY);
    const cell = target?.closest?.(".experiment-plate-cell");
    return cell && grid.contains(cell) ? cell : null;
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
    localSelection = rectangleSelection(anchor, anchor);
    if (additive && baseSelection.has(cell.dataset.well)) {
      localSelection.delete(cell.dataset.well);
    }
    paintSelection();
  }

  function continueSelection(event) {
    if (!dragging || anchor === null) {
      return;
    }
    const cell = cellAtPoint(event.clientX, event.clientY);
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
    commitSelection();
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

  grid.addEventListener("pointerdown", beginSelection);
  grid.addEventListener("pointermove", continueSelection);
  window.addEventListener("pointerup", finishSelection);
  window.addEventListener("pointercancel", finishSelection);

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
    window.removeEventListener("pointerup", finishSelection);
    window.removeEventListener("pointercancel", finishSelection);
  };
}

export default { render };


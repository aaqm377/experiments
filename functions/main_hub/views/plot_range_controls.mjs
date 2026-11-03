// Display/interaction only. The Python plot adapter remains authoritative for
// finite values, increasing bounds, log domains and schedule semantics.
function pairs(value) {
  try {
    const parsed = JSON.parse(value);
    return Array.isArray(parsed) && parsed.every(pair => Array.isArray(pair) && pair.length === 2 &&
      pair.every(number => number === null || typeof number === 'number')) ? parsed : null;
  } catch { return null; }
}

function axisBounds(value) {
  const parsed = pairs(`[${value}]`);
  return parsed === null ? null : parsed[0];
}

function numberValue(input) {
  return input.value.trim() !== '' && Number.isFinite(input.valueAsNumber) ? input.valueAsNumber : null;
}

function render({model, el}) {
  const root = document.createElement('div');
  root.className = 'plot-range-editor';
  root.style.cssText = 'display:flex;flex-direction:column;gap:.5rem;min-width:0;max-width:100%;font:inherit';
  el.append(root);
  const disabled = model.get('disabled');
  const commit = value => {
    if (value !== model.get('value')) { model.set('value', value); model.save_changes(); }
  };
  const warning = document.createElement('span');
  warning.style.cssText = 'color:#b91c1c;overflow-wrap:anywhere;font-size:.9em';
  warning.setAttribute('role', 'status');
  function numeric(label, onCommit) {
    const wrapper = document.createElement('label');
    wrapper.style.cssText = 'display:flex;flex-direction:column;gap:.25rem;min-width:0';
    const title = document.createElement('span'); title.textContent = label;
    const input = document.createElement('input'); input.type = 'number'; input.step = 'any';
    input.disabled = disabled; input.setAttribute('aria-label', label);
    input.style.cssText = 'min-width:0;width:100%;box-sizing:border-box;border:1px solid #9ca3af;border-radius:.3rem;padding:.35rem;background:var(--background,white);color:inherit';
    input.addEventListener('change', onCommit);
    input.addEventListener('blur', onCommit);
    input.addEventListener('keydown', event => { if (event.key === 'Enter') input.blur(); });
    wrapper.append(title, input);
    return {wrapper, input};
  }
  const setNumber = (input, value) => {
    const text = value === null || value === undefined ? '' : String(value);
    if (input.value !== text) input.value = text;
  };
  const button = (text, action) => {
    const result = document.createElement('button'); result.type = 'button'; result.textContent = text;
    result.disabled = disabled;
    result.style.cssText = 'border:1px solid #9ca3af;border-radius:.3rem;padding:.3rem .5rem;background:var(--background,white);color:inherit;cursor:pointer';
    result.addEventListener('click', action); return result;
  };

  let sync;
  if (model.get('kind') === 'number') {
    const title = document.createElement('span'); title.textContent = model.get('label');
    const row = document.createElement('div');
    row.style.cssText = 'display:flex;align-items:center;gap:.5rem;min-width:0';
    const slider = document.createElement('input'); slider.type = 'range';
    const minimum = model.get('minimum'), maximum = model.get('maximum'), step = model.get('step');
    slider.min = String(minimum); slider.max = String(maximum); slider.step = 'any';
    slider.disabled = disabled; slider.setAttribute('aria-label', model.get('label') + ' slider');
    slider.style.cssText = 'min-width:0;flex:1 1 5rem;width:100%';
    const field = numeric(model.get('label'), () => commit(JSON.stringify(numberValue(field.input))));
    field.input.step = String(step);
    field.wrapper.firstChild.remove();
    field.wrapper.style.cssText = 'min-width:0;flex:0 1 6.5rem';
    const emptyLabel = model.get('empty_label');
    const status = document.createElement('div');
    status.style.cssText = 'display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:.3rem;min-width:0;font-size:.9em';
    const note = document.createElement('span'); note.style.overflowWrap = 'anywhere';
    status.append(note);
    if (emptyLabel) {
      field.input.placeholder = 'Original';
      status.append(button('Original', () => commit('null')));
    }
    const clamp = value => Math.min(maximum, Math.max(minimum, value));
    const snap = value => clamp(Number((Math.round(value / step) * step).toFixed(8)));
    const displayDraft = value => {
      slider.value = String(value); field.input.value = String(value);
      slider.setAttribute('aria-valuetext', String(value));
    };
    // Dragging updates the number locally. Only release sends a new plot value.
    slider.addEventListener('input', () => displayDraft(snap(slider.valueAsNumber)));
    slider.addEventListener('change', () => commit(JSON.stringify(snap(slider.valueAsNumber))));
    const keys = ['ArrowRight','ArrowUp','ArrowLeft','ArrowDown','Home','End'];
    slider.addEventListener('keydown', event => {
      if (!keys.includes(event.key)) return;
      event.preventDefault();
      const value = event.key === 'Home' ? minimum : event.key === 'End' ? maximum :
        slider.valueAsNumber + (['ArrowRight','ArrowUp'].includes(event.key) ? step : -step);
      displayDraft(snap(value));
    });
    slider.addEventListener('keyup', event => {
      if (keys.includes(event.key)) commit(JSON.stringify(snap(slider.valueAsNumber)));
    });
    row.append(slider, field.wrapper); root.append(title, row, status);
    sync = () => {
      const value = JSON.parse(model.get('value'));
      setNumber(field.input, value);
      // A coarse slider thumb never rounds/clamps the authoritative typed value.
      const position = Number.isFinite(value) ? value : JSON.parse(model.get('seed'));
      slider.value = String(clamp(position));
      slider.setAttribute('aria-valuetext', value === null ? (emptyLabel || 'No value') : String(value));
      const invalid = value === null ? !emptyLabel : value < minimum || value > maximum;
      field.input.setAttribute('aria-invalid', String(Boolean(invalid)));
      note.textContent = value === null ? (emptyLabel || 'Enter a number.') :
        invalid ? `Outside slider range (${minimum} to ${maximum}); the exact entry is retained.` : '';
      note.style.color = invalid ? '#b91c1c' : 'inherit';
      status.style.display = emptyLabel || note.textContent ? 'flex' : 'none';
    };
  } else if (model.get('kind') === 'axis') {
    const axis = model.get('axis');
    let draft = axisBounds(model.get('value')) || axisBounds(model.get('seed')) || [0, 1];
    const label = document.createElement('label'); label.textContent = `${axis} limits`;
    label.style.cssText = 'display:flex;flex-direction:column;gap:.25rem';
    const mode = document.createElement('select'); mode.setAttribute('aria-label', `${axis} limits`);
    mode.disabled = disabled; mode.style.cssText = 'width:100%;min-width:0';
    for (const [value, text] of [['auto','Auto'], ['manual','Manual']]) {
      const option = document.createElement('option'); option.value = value; option.textContent = text; mode.append(option);
    }
    label.append(mode);
    const bounds = document.createElement('div');
    bounds.style.cssText = 'display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:.5rem;min-width:0';
    const fields = [0,1].map(index => numeric(`${axis} ${index === 0 ? 'minimum' : 'maximum'}`, () => {
      draft = fields.map(field => numberValue(field.input)); commit(JSON.stringify(draft));
    }));
    fields.forEach(field => bounds.append(field.wrapper));
    mode.addEventListener('change', () => commit(mode.value === 'auto' ? 'auto' : JSON.stringify(draft)));
    root.append(label, bounds, warning);
    sync = () => {
      const value = model.get('value'); const auto = value.trim().toLowerCase() === 'auto';
      const parsed = auto ? null : axisBounds(value);
      if (parsed) draft = parsed;
      mode.value = auto ? 'auto' : 'manual'; bounds.style.display = auto ? 'none' : 'grid';
      fields.forEach((field, index) => setNumber(field.input, draft[index]));
      warning.textContent = !auto && parsed === null ? 'Invalid axis limits. Enter a minimum and maximum to correct them.' : '';
    };
  } else {
    const rows = document.createElement('div'); rows.style.cssText = 'display:flex;flex-direction:column;gap:.5rem;min-width:0';
    let inputs = [];
    const current = () => pairs(model.get('value')) || [];
    const add = button('Add interval', () => {
      const value = current().map(pair => [...pair]);
      const start = value.length && Number.isFinite(value[value.length-1][1]) ? value[value.length-1][1] : 0;
      value.push([start,start + 1]); commit(JSON.stringify(value));
    });
    const advanced = document.createElement('details');
    const summary = document.createElement('summary'); summary.textContent = 'Advanced: interval JSON';
    const json = document.createElement('textarea'); json.rows = 3; json.disabled = disabled;
    json.setAttribute('aria-label', 'Intervals JSON');
    json.style.cssText = 'width:100%;min-width:0;box-sizing:border-box;white-space:pre-wrap;overflow-wrap:anywhere;margin-top:.5rem;font-family:monospace';
    json.addEventListener('change', () => commit(json.value));
    json.addEventListener('blur', () => commit(json.value));
    advanced.append(summary, json);
    root.append(rows, add, warning, advanced);
    sync = () => {
      const parsed = pairs(model.get('value')); const value = parsed || [];
      if (parsed === null) advanced.open = true;
      // Keep stable inputs/buttons across ordinary edits so blur cannot swallow
      // an Add/Remove click or replace the next focused endpoint.
      if (inputs.length !== value.length) {
        rows.replaceChildren(); inputs = [];
        value.forEach((pair, index) => {
          const row = document.createElement('div');
          row.style.cssText = 'display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr) max-content;align-items:end;gap:.4rem;min-width:0';
          const fields = [0,1].map(endpoint => numeric(`${endpoint === 0 ? 'Start' : 'End'} ${index+1}`, () => {
            const updated = current().map(pair => [...pair]);
            if (updated[index]) { updated[index] = fields.map(field => numberValue(field.input)); commit(JSON.stringify(updated)); }
          }));
          const remove = button('Remove', () => commit(JSON.stringify(current().filter((_, item) => item !== index))));
          remove.setAttribute('aria-label', `Remove interval ${index+1}`);
          fields.forEach(field => row.append(field.wrapper)); row.append(remove); rows.append(row); inputs.push(fields);
        });
      }
      inputs.forEach((fields,index) => fields.forEach((field,endpoint) => setNumber(field.input, value[index][endpoint])));
      if (json.value !== model.get('value')) json.value = model.get('value');
      add.disabled = disabled || parsed === null;
      warning.textContent = parsed === null ? 'Invalid interval JSON. Correct the advanced JSON to resume editing rows.' :
        value.length === 0 ? 'No intervals. Add an interval to show a light period.' : '';
    };
  }
  model.on('change:value', sync); sync();
  return () => model.off('change:value', sync);
}

export default {render};

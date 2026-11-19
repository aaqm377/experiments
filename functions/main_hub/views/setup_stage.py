"""Accessible persistent stage selector for integrated experiment setup."""

import anywidget
import traitlets


class SetupStageSelector(anywidget.AnyWidget):
    value = traitlets.Enum(["Start", "Conditions", "Plate layout", "Configuration", "Review & save"],
                           default_value="Start").tag(sync=True)
    _esm = """
    function render({model, el}) {
      const nav = document.createElement('nav');
      nav.setAttribute('aria-label', 'Setup stages');
      nav.style.cssText = 'display:flex;flex-direction:column;gap:.35rem;min-width:0';
      const title = document.createElement('strong'); title.textContent = 'Setup stage';
      nav.append(title);
      const stages = ['Start', 'Conditions', 'Plate layout', 'Configuration', 'Review & save'];
      const buttons = stages.map(stage => {
        const button = document.createElement('button');
        button.type = 'button'; button.textContent = stage;
        button.addEventListener('click', () => { model.set('value', stage); model.save_changes(); });
        nav.append(button); return button;
      });
      function sync() {
        buttons.forEach((button, i) => {
          const active = model.get('value') === stages[i];
          button.setAttribute('aria-current', active ? 'step' : 'false');
          button.style.cssText = 'width:100%;text-align:left;white-space:normal;overflow-wrap:anywhere;'
            + 'border:1px solid ' + (active ? '#2563eb' : '#9ca3af') + ';border-radius:.4rem;'
            + 'padding:.55rem .65rem;cursor:pointer;font:inherit;'
            + (active ? 'background:#2563eb;color:white;font-weight:700;' : 'background:var(--background,white);color:inherit;');
        });
      }
      el.append(nav); model.on('change:value', sync); sync();
      return () => model.off('change:value', sync);
    }
    export default {render};
    """

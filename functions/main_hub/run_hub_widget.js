function render({ model, el }) {
  el.classList.add("experiment-run-hub-widget");
  el.style.display = "block";
  el.style.width = "100%";
  el.style.height = `${model.get("height") || 1200}px`;

  const iframe = document.createElement("iframe");
  iframe.title = "Current experiment run hub";
  iframe.style.display = "block";
  iframe.style.width = "100%";
  iframe.style.height = "100%";
  iframe.style.border = "0";
  el.appendChild(iframe);

  const pendingButtons = new Map();

  function installDownloadButtons() {
    const document = iframe.contentDocument;
    if (!document) {
      return;
    }

    const style = document.createElement("style");
    style.dataset.runHubDownloads = "true";
    style.textContent = `
      .plot-action-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-top: 5px;
        font-size: 0.78rem;
      }
      .plot-action-row .plot-actions {
        display: inline;
        margin-top: 0;
      }
      .plot-svg-download {
        appearance: none;
        padding: 0;
        border: 0;
        background: transparent;
        color: var(--accent-strong, #1565c0);
        cursor: pointer;
        font: inherit;
        text-decoration: underline;
        text-underline-offset: 2px;
      }
      .plot-svg-download:disabled {
        color: var(--muted, #667085);
        cursor: wait;
        text-decoration: none;
      }
    `;
    document.head.appendChild(style);

    const downloads = model.get("downloads") || {};
    for (const card of document.querySelectorAll("[data-plot-card]")) {
      if (card.querySelector(".plot-svg-download")) {
        continue;
      }
      const key = card.dataset.plotKey;
      const explicitId = card.dataset.svgDownloadId;
      const download = downloads[explicitId] || downloads[key];
      const openLink = card.querySelector(".plot-actions");
      if (!download || !openLink) {
        continue;
      }

      const row = document.createElement("div");
      row.className = "plot-action-row";
      openLink.parentNode.insertBefore(row, openLink);
      row.appendChild(openLink);

      const button = document.createElement("button");
      button.type = "button";
      button.className = "plot-svg-download";
      button.textContent = "Download SVG";
      button.dataset.downloadId = download.id;
      button.addEventListener("click", () => {
        const nonce = `${Date.now()}-${Math.random().toString(16).slice(2)}`;
        button.disabled = true;
        button.textContent = "Preparing SVG…";
        button.dataset.requestNonce = nonce;
        pendingButtons.set(nonce, button);
        model.set("download_request", {
          nonce,
          download_id: download.id,
        });
        model.save_changes();
      });
      row.appendChild(button);
    }
  }

  function downloadResponse() {
    const response = model.get("download_response") || {};
    const nonce = response.nonce;
    if (!nonce || !pendingButtons.has(nonce)) {
      return;
    }
    const button = pendingButtons.get(nonce);
    pendingButtons.delete(nonce);

    if (response.error) {
      button.disabled = false;
      button.textContent = "Retry SVG";
      button.title = response.error;
      return;
    }

    const binary = atob(response.base64 || "");
    const bytes = new Uint8Array(binary.length);
    for (let index = 0; index < binary.length; index += 1) {
      bytes[index] = binary.charCodeAt(index);
    }
    const blob = new Blob([bytes], { type: "image/svg+xml" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = response.filename || "plot.svg";
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    button.dataset.downloadComplete = response.filename || "plot.svg";
    setTimeout(() => URL.revokeObjectURL(url), 1000);

    button.disabled = false;
    button.textContent = "Download SVG";
    button.title = "";
  }

  function loadReport() {
    pendingButtons.clear();
    iframe.srcdoc = model.get("report_html") || "";
  }

  iframe.addEventListener("load", installDownloadButtons);
  model.on("change:report_html", loadReport);
  model.on("change:download_response", downloadResponse);
  function updateHeight() {
    el.style.height = `${model.get("height") || 1200}px`;
  }

  model.on("change:height", updateHeight);
  loadReport();

  return () => {
    model.off("change:report_html", loadReport);
    model.off("change:download_response", downloadResponse);
    model.off("change:height", updateHeight);
    pendingButtons.clear();
  };
}

export default { render };

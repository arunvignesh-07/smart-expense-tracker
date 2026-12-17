// Makes download buttons work inside the Android app.
//
// Streamlit saves files by clicking a hidden <a download href="blob:...">.
// Android's WebView ignores such clicks, so inside the native app we write
// the file to the app cache and open the system share sheet instead, where
// the user can pick "Save to Downloads", Google Drive, e-mail, etc.
// In a normal browser this script does nothing.
(() => {
  "use strict";

  const isNative = () => Boolean(window.Capacitor?.isNativePlatform?.());
  const plugin = (name) => window.Capacitor.Plugins?.[name] ?? window.Capacitor.registerPlugin(name);

  const toBase64 = (blob) =>
    new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result).split(",", 2)[1] ?? "");
      reader.onerror = () => reject(reader.error);
      reader.readAsDataURL(blob);
    });

  async function saveAndShare(href, filename) {
    const blob = await (await fetch(href)).blob();
    const name = (filename || "download").replace(/[\\/:*?"<>|]+/g, "_");
    const { uri } = await plugin("Filesystem").writeFile({
      path: name,
      data: await toBase64(blob),
      directory: "CACHE",
    });
    await plugin("Share").share({ title: name, files: [uri], dialogTitle: `Save or share ${name}` });
  }

  // Streamlit revokes the blob URL right after clicking; keep it alive a bit
  // longer so the file can still be read.
  const revoke = URL.revokeObjectURL.bind(URL);
  URL.revokeObjectURL = (url) => {
    if (isNative()) setTimeout(() => revoke(url), 60_000);
    else revoke(url);
  };

  const click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (isNative() && this.hasAttribute("download") && /^(blob|data):/.test(this.href)) {
      saveAndShare(this.href, this.getAttribute("download")).catch((error) => {
        const message = String(error?.message ?? error);
        if (!/cancel/i.test(message)) window.alert(`Could not save the file: ${message}`);
      });
      return;
    }
    return click.call(this);
  };
})();

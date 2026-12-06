import { apiRequest } from './api.js';

const widgets = new Map();
let scriptReady;
let configReady;

function loadScript() {
  if (!scriptReady) {
    scriptReady = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.onload = resolve;
      script.onerror = () => {
        scriptReady = null;
        script.remove();
        reject(new Error('No se pudo cargar el CAPTCHA. Volvé a abrir el formulario.'));
      };
      document.head.append(script);
    });
  }
  return scriptReady;
}

export async function mountCaptcha(id) {
  configReady ??= apiRequest('/public-config').catch(error => {
    configReady = null;
    throw error;
  });
  const config = await configReady;
  if (!config.turnstileConfigured) throw new Error('CAPTCHA sin configurar en el servidor.');
  await loadScript();
  if (!widgets.has(id)) {
    const container = document.getElementById(id);
    widgets.set(id, window.turnstile.render(container, {
      sitekey: config.turnstileSiteKey,
      size: container.clientWidth < 300 ? 'compact' : 'flexible'
    }));
  }
}

export function captchaToken(id) {
  if (!widgets.has(id)) return '';
  return window.turnstile.getResponse(widgets.get(id)) || '';
}

export function resetCaptcha(id) {
  if (widgets.has(id)) window.turnstile.reset(widgets.get(id));
}

document.addEventListener('DOMContentLoaded', () => {
  const dialog = document.getElementById('neighbor-registration');
  const form = document.getElementById('neighbor-register-form');
  const feedback = document.getElementById('register-status');
  const button = form.querySelector('[type=submit]');
  form.elements.zona.innerHTML = document.getElementById('rep-zona').innerHTML;
  document.getElementById('open-neighbor-registration').addEventListener('click', async () => {
    feedback.textContent = '';
    dialog.showModal();
    button.disabled = true;
    try {
      await mountCaptcha('register-captcha');
      button.disabled = false;
    } catch (error) {
      feedback.textContent = error.message;
    }
  });
  document.getElementById('cancel-neighbor-registration').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => resetCaptcha('register-captcha'));
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const turnstileToken = captchaToken('register-captcha');
    if (!turnstileToken) {
      feedback.textContent = 'Completá la verificación CAPTCHA.';
      return;
    }
    button.disabled = true;
    const data = Object.fromEntries(new FormData(form));
    try {
      await apiRequest('/vecinos/registro', {
        method: 'POST',
        body: JSON.stringify({ ...data, turnstileToken })
      });
      form.reset();
      dialog.close();
      window.dispatchEvent(new CustomEvent('sat:neighbor-registered', { detail: { email: data.email.trim() } }));
    } catch (error) {
      feedback.textContent = error.message;
    } finally {
      resetCaptcha('register-captcha');
      button.disabled = false;
    }
  });
});

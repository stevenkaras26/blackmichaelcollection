'use strict';
(async function () {
  const form = document.querySelector('#shipping-form');
  if (!form) return;
  const fieldset = document.querySelector('#shipping-fields');
  const button = document.querySelector('#shipping-submit');
  const status = document.querySelector('#shipping-status');
  const continueLink = document.querySelector('#shipping-continue');
  const say = (message, focus = false) => {
    status.textContent = message;
    if (focus) status.focus();
  };
  // A public checkout link or service endpoint is never accepted from the URL.
  const slug = new URLSearchParams(location.search).get('piece');
  if (!slug || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) {
    say('Select a piece from the collection before entering shipping information.'); return;
  }
  let item, endpoint, checkout;
  try {
    const [catalogResponse, settingsResponse] = await Promise.all([
      fetch('content/products.json', {cache:'no-store'}),
      fetch('content/site.json', {cache:'no-store'})
    ]);
    if (!catalogResponse.ok || !settingsResponse.ok) throw new Error('Catalog unavailable');
    const [products, settings] = await Promise.all([catalogResponse.json(), settingsResponse.json()]);
    item = products.find(p => p.slug === slug && p.status === 'available' &&
      Number.isFinite(p.price) && p.price > 0 && p.checkoutUrl);
    if (!item) throw new Error('Unavailable item');
    checkout = new URL(item.checkoutUrl);
    if (checkout.protocol !== 'https:' || checkout.hostname !== 'link.clover.com' ||
        checkout.port || checkout.username || checkout.password ||
        !/^\/urlshortener\/[A-Za-z0-9]+$/.test(checkout.pathname) ||
        checkout.search || checkout.hash) throw new Error('Invalid checkout');
    endpoint = new URL(settings.shippingFormEndpoint || 'https://formspree.io/');
    if (endpoint.origin !== 'https://formspree.io' || endpoint.username || endpoint.password ||
        !/^\/f\/[A-Za-z0-9]+$/.test(endpoint.pathname) ||
        endpoint.search || endpoint.hash) throw new Error('Shipping service not configured');
  } catch {
    say('Online checkout is not available for this piece right now. Please contact us or return to the collection.'); return;
  }
  const price = new Intl.NumberFormat('en-US', {style:'currency', currency:'USD'}).format(item.price);
  const specimen = item.details?.['Specimen no.'];
  document.querySelector('#shipping-back').href = 'product-' + item.slug + '.html';
  document.querySelector('#shipping-summary-heading').textContent = item.name;
  document.querySelector('#shipping-price').textContent = price + ' USD';
  if (specimen) {
    const ref = document.querySelector('#shipping-specimen');
    ref.textContent = 'Specimen no. ' + specimen; ref.hidden = false;
  }
  document.querySelector('#shipping-free').hidden = false;
  const ref = typeof crypto.randomUUID === 'function' ? crypto.randomUUID() :
    Array.from(crypto.getRandomValues(new Uint32Array(4)), x => x.toString(16)).join('-');
  let busy = false, saved = false;
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (busy || saved) return;
    // Reject empty/whitespace-only required text fields in addition to browser validation.
    for (const field of form.querySelectorAll('input[required]:not([type=checkbox])')) {
      field.value = field.value.trim();
      if (!field.value) {field.reportValidity(); return;}
    }
    if (!form.reportValidity()) return;
    const data = new FormData(form);
    data.set('_subject', 'Shipping details — ' + item.name + (specimen ? ' (#' + specimen + ')' : ''));
    data.set('product_name', item.name);
    data.set('product_slug', item.slug);
    data.set('specimen_number', specimen || 'N/A');
    data.set('listing_price', price + ' USD');
    data.set('shipping_cost', 'Free shipping');
    data.set('checkout_status', 'Shipping submitted; payment not yet made');
    data.set('shipping_reference', ref);
    busy = true;
    fieldset.disabled = true;
    button.textContent = 'Saving shipping details…';
    say('Recording your shipping details. Please wait.');
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 20000);
    try {
      const response = await fetch(endpoint.href, {
        method:'POST', body:data, headers:{Accept:'application/json'},
        credentials:'omit', redirect:'error', cache:'no-store', signal:controller.signal
      });
      if (!response.ok || !(response.headers.get('content-type') || '').includes('application/json')) throw new Error('Submission not confirmed');
      const result = await response.json();
      if (!result || result.ok === false || result.error || result.errors?.length) throw new Error('Submission not confirmed');
      saved = true;
      form.reset();
      form.hidden = true;
      say('Shipping information recorded. Continuing to Clover for payment.', true);
      continueLink.href = checkout.href;
      continueLink.hidden = false;
      location.assign(checkout.href);
    } catch {
      if (saved) {
        say('Shipping information recorded. Use Continue to Clover to proceed.', true);
      } else {
        say('We could not confirm that your address was recorded. Your payment has not started. Please retry or contact us for help.', true);
        fieldset.disabled = false;
        button.textContent = 'Save shipping details & continue to Clover ↗';
      }
    } finally {
      clearTimeout(timer); busy = false;
    }
  });
  form.hidden = false; fieldset.disabled = false; say('');
})();
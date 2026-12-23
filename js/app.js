/* Happy Paws Petshop — Interactive UI Helpers */

function formatRupiahJS(angka) {
  return 'Rp ' + Number(angka || 0).toLocaleString('id-ID');
}

/* Auto-dismiss flash alerts after 6 seconds */
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-auto-dismiss]').forEach((el) => {
    setTimeout(() => {
      el.style.transition = 'opacity 0.3s ease';
      el.style.opacity = '0';
      setTimeout(() => el.remove(), 300);
    }, 6000);
  });
});

/* Sidebar mobile drawer */
function toggleSidebar() {
  const sidebar = document.getElementById('admin-sidebar');
  const backdrop = document.getElementById('sidebar-backdrop');
  if (!sidebar || !backdrop) return;
  sidebar.classList.toggle('-translate-x-full');
  backdrop.classList.toggle('hidden');
}

/* Live Polymorphism Estimator (Check-In, Booking Hotel, Landing Page) */
async function updatePolymorphismPreview(config) {
  const {
    petSelectId,
    jenisSelectId,
    beratInputId,
    serviceSelectId,
    masukInputId,
    keluarInputId,
    lamaInputId,
    outputContainerId,
    cageSelectId,
  } = config;

  const container = document.getElementById(outputContainerId);
  if (!container) return;

  const params = new URLSearchParams();
  const petEl = petSelectId ? document.getElementById(petSelectId) : null;
  const jenisEl = jenisSelectId ? document.getElementById(jenisSelectId) : null;
  const beratEl = beratInputId ? document.getElementById(beratInputId) : null;
  const srvEl = serviceSelectId ? document.getElementById(serviceSelectId) : null;
  const masukEl = masukInputId ? document.getElementById(masukInputId) : null;
  const keluarEl = keluarInputId ? document.getElementById(keluarInputId) : null;
  const lamaEl = lamaInputId ? document.getElementById(lamaInputId) : null;

  if (petEl) {
    if (!petEl.value) return;
    params.set('pet_id', petEl.value);
    if (cageSelectId) {
      filterCagesByPet(petEl, document.getElementById(cageSelectId));
    }
  } else if (jenisEl) {
    params.set('jenis', jenisEl.value);
    params.set('berat_kg', beratEl ? beratEl.value || '5' : '5');
  }

  if (srvEl && srvEl.value) params.set('service_id', srvEl.value);
  if (masukEl && keluarEl && masukEl.value && keluarEl.value) {
    params.set('tanggal_masuk', masukEl.value);
    params.set('tanggal_keluar', keluarEl.value);
  } else if (lamaEl) {
    params.set('lama_hari', lamaEl.value || '1');
  }

  try {
    const res = await fetch('/api/hitung-biaya?' + params.toString());
    const data = await res.json();
    if (!data.ok) {
      container.innerHTML = `<div class="text-sm text-rose-600 font-medium">${data.error}</div>`;
      return;
    }

    const setVal = (id, text) => {
      const el = document.getElementById(id);
      if (el) el.textContent = text;
    };
    setVal('poly-kelas', `${data.kelas_oop}(HewanPeliharaan)`);
    setVal('poly-ket', data.keterangan);
    setVal('poly-rumus', data.rumus);
    setVal('poly-lama', `${data.lama_hari} hari`);
    setVal('poly-inap', data.biaya_menginap_fmt);
    setVal('poly-layanan-nama', data.nama_layanan);
    setVal('poly-layanan', data.biaya_layanan_fmt);
    setVal('poly-total', data.grand_total_fmt);
  } catch (err) {
    console.error('Gagal menghitung polymorphism:', err);
  }
}

/* Filter available cages dropdown based on selected pet's species */
function filterCagesByPet(petSelect, cageSelect) {
  if (!petSelect || !cageSelect) return;
  const selectedOpt = petSelect.options[petSelect.selectedIndex];
  const petJenis = selectedOpt ? selectedOpt.getAttribute('data-jenis') : '';
  let firstVisible = null;
  let currentStillVisible = false;

  Array.from(cageSelect.options).forEach((opt) => {
    if (!opt.value) return;
    const cageJenis = opt.getAttribute('data-jenis');
    const match = !petJenis || cageJenis === petJenis;
    opt.hidden = !match;
    opt.disabled = !match;
    if (match && !firstVisible) firstVisible = opt;
    if (match && opt.selected) currentStillVisible = true;
  });

  if (!currentStillVisible) {
    if (firstVisible) {
      cageSelect.value = firstVisible.value;
    } else {
      cageSelect.value = '';
    }
  }
}

/* Chat polling & async send */
function initChatRoom(options) {
  const { roleSaya, customerId, messagesBoxId, formId, inputId } = options;
  const box = document.getElementById(messagesBoxId);
  const form = document.getElementById(formId);
  const input = document.getElementById(inputId);
  if (!box || !form || !input) return;

  let lastCount = -1;
  let lastId = -1;

  async function loadMessages() {
    if (roleSaya === 'Admin' && !customerId) return;
    const url = roleSaya === 'Admin'
      ? `/api/chat/messages?customer_id=${customerId}`
      : '/api/chat/messages';
    try {
      const res = await fetch(url);
      const data = await res.json();
      if (!data.ok) return;
      const msgs = data.messages || [];
      const newestId = msgs.length ? msgs[msgs.length - 1].id : 0;
      if (msgs.length === lastCount && newestId === lastId) return;
      lastCount = msgs.length;
      lastId = newestId;

      if (!msgs.length) {
        box.innerHTML = `<div class="h-full flex items-center justify-center text-sm text-[#66707A] italic py-12">Belum ada percakapan. Mulai kirim pesan di bawah.</div>`;
        return;
      }

      box.innerHTML = msgs.map((m) => {
        const isMe = m.pengirim_role === roleSaya;
        const waktu = (m.waktu || '').slice(5, 16);
        const sender = isMe ? 'Anda' : (m.pengirim_role === 'Admin' ? 'Admin Toko' : 'Customer');
        const bubbleClass = isMe
          ? 'bg-[#4E7D71] text-white rounded-2xl rounded-br-sm'
          : 'bg-white border border-[#ECEAE4] text-[#1F2933] rounded-2xl rounded-bl-sm';
        const alignClass = isMe ? 'items-end' : 'items-start';
        return `
          <div class="flex flex-col ${alignClass} mb-3">
            <span class="text-[11px] text-[#66707A] mb-1 px-1">${sender} • ${waktu}</span>
            <div class="max-w-[78%] px-4 py-2.5 text-sm leading-relaxed shadow-xs ${bubbleClass}">${escapeHtml(m.isi)}</div>
          </div>
        `;
      }).join('');
      box.scrollTop = box.scrollHeight;
    } catch (err) {
      console.error('Chat refresh error:', err);
    }
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const isi = input.value.trim();
    if (!isi) return;
    const payload = roleSaya === 'Admin' ? { customer_id: customerId, isi } : { isi };
    try {
      const res = await fetch('/api/chat/send', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (data.ok) {
        input.value = '';
        await loadMessages();
      } else {
        alert(data.error || 'Gagal mengirim pesan.');
      }
    } catch (err) {
      alert('Koneksi bermasalah saat mengirim pesan.');
    }
  });

  loadMessages();
  setInterval(loadMessages, 3000);
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/* Tap-to-select species cards on Landing Page calculator */
function selectLandingSpecies(jenis) {
  const select = document.getElementById('sim-jenis');
  const berat = document.getElementById('sim-berat');
  if (!select) return;
  select.value = jenis;

  if (berat) {
    if (jenis === 'Kucing') berat.value = '4.2';
    else if (jenis === 'Anjing') berat.value = '14.0';
    else if (jenis === 'Kelinci') berat.value = '1.5';
  }

  document.querySelectorAll('.species-card').forEach((card) => {
    card.classList.toggle('active', card.getAttribute('data-species') === jenis);
  });

  updatePolymorphismPreview({
    jenisSelectId: 'sim-jenis',
    beratInputId: 'sim-berat',
    lamaInputId: 'sim-lama',
    serviceSelectId: 'sim-service',
    outputContainerId: 'sim-output'
  });
}

/* Open WhatsApp prefilled with the message typed in web chat */
function bukaWaDenganPesan(waNumber, inputId, namaUser) {
  const input = document.getElementById(inputId);
  const isi = input ? input.value.trim() : '';
  const salam = namaUser ? `Halo Admin Happy Paws, saya ${namaUser}. ` : 'Halo Admin Happy Paws, ';
  const teks = isi ? salam + isi : salam + 'saya ingin berkonsultasi mengenai perawatan anabul saya.';
  const url = `https://wa.me/${waNumber}?text=${encodeURIComponent(teks)}`;
  window.open(url, '_blank', 'noopener');
}

const mic = document.querySelector('#mic');
const status_line = document.querySelector('#status');
const fields = mic.form.elements;
document.querySelectorAll('.choose').forEach(button => {
    button.onclick = () => {
        fields.number.value = button.dataset.room;
        for (const key of ['start', 'end', 'guests']) {
            fields[key].value = document.querySelector('[name="'+key+'"]').value;
        }
        fields.first.focus();
    };
});
function finish(message) {
    status_line.textContent = message;
    mic.disabled = false;
}
function fill(text) {
    const words = text.trim().replace(/[.,]+$/, '').split(/\s+/);
    fields.last.value = words.length > 1 ? words.pop() : '';
    fields.first.value = words.join(' ');
    finish('Ad ve soyadı kontrol edin.');
}
function browser_voice() {
    const speech = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!speech) return finish('Tarayıcı ses tanımayı desteklemiyor. Elle giriş yapın.');
    const listener = new speech();
    listener.lang = 'tr-TR';
    listener.onresult = event => fill(event.results[0][0].transcript);
    listener.onerror = () => finish('Ses alınamadı. Mikrofon iznini kontrol edin.');
    listener.onend = () => { if (mic.disabled) finish('Ses algılanmadı.'); };
    listener.start();
}
mic.onclick = async () => {
    mic.disabled = true;
    status_line.textContent = 'Adınızı ve soyadınızı söyleyin…';
    let stream;
    try {
        if (mic.dataset.server === '0') return browser_voice();
        stream = await navigator.mediaDevices.getUserMedia({audio:true});
        const recorder = new MediaRecorder(stream);
        const chunks = [];
        recorder.ondataavailable = event => chunks.push(event.data);
        recorder.onstop = async () => {
            stream.getTracks().forEach(track => track.stop());
            status_line.textContent = 'Ses işleniyor…';
            try {
                const body = new FormData();
                body.append('audio', new Blob(chunks, {type:recorder.mimeType}));
                const response = await fetch('/api/transcribe', {
                    method:'POST', body, headers:{'X-CSRF-Token':fields.token.value}
                });
                const result = await response.json();
                if (result.fallback) return browser_voice();
                if (!response.ok) return finish(result.error);
                fill(result.text);
            } catch { finish('Ses hizmetine ulaşılamadı.'); }
        };
        recorder.start();
        setTimeout(() => { if (recorder.state === 'recording') recorder.stop(); }, 5000);
    } catch {
        stream?.getTracks().forEach(track => track.stop());
        finish('Mikrofonu ve tarayıcı izinlerini kontrol edin.');
    }
};

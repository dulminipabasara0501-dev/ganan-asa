const TEXT = {
  si: { title: "ගණන් ඇස", change: "භාෂාව වෙනස් කරන්න", camera: "කැමරාව විවෘත කරන්න",
        upload: "උඩුගත කරන්න", total: "වස්තු ගණන", saveImage: "රූපය බාගන්න", saveJson: "දත්ත ගොනුව බාගන්න", none: "වස්තු කිසිවක් හමු නොවීය", capture: "ඡායාරූපය ගන්න", wait: "රැඳී සිටින්න…",
        bad_type: "JPG, PNG හෝ WEBP ගොනුවක් පමණක් තෝරන්න", bad_file: "ගොනුව කියවිය නොහැක",
        too_large: "ගොනුව ඉතා විශාලයි", no_camera: "කැමරාව භාවිත කළ නොහැක. ඡායාරූපයක් උඩුගත කරන්න",
        server: "දෝෂයක් ඇති විය. නැවත උත්සාහ කරන්න" },
  ta: { title: "எண்ணும் கண்", change: "மொழியை மாற்று", camera: "கேமராவைத் திற",
        upload: "பதிவேற்று", total: "பொருட்களின் எண்ணிக்கை", saveImage: "படத்தைப் பதிவிறக்கு", saveJson: "தரவுக் கோப்பைப் பதிவிறக்கு", none: "பொருட்கள் எதுவும் கண்டறியப்படவில்லை", capture: "புகைப்படம் எடு", wait: "காத்திருக்கவும்…",
        bad_type: "JPG, PNG அல்லது WEBP கோப்பை மட்டும் தேர்வு செய்யவும்", bad_file: "கோப்பைப் படிக்க முடியவில்லை",
        too_large: "கோப்பு மிகப் பெரியது", no_camera: "கேமராவைப் பயன்படுத்த முடியவில்லை. ஒரு படத்தைப் பதிவேற்றவும்",
        server: "பிழை ஏற்பட்டது. மீண்டும் முயற்சிக்கவும்" }
};
const $ = id => document.getElementById(id);
let lang = "si", stream = null;

function say(key) { $("message").textContent = key ? TEXT[lang][key] : ""; }

function stopCamera() {
  if (stream) stream.getTracks().forEach(t => t.stop());
  stream = null;
  $("cameraBox").hidden = true;
}

document.querySelectorAll("[data-lang]").forEach(button => button.onclick = () => {
  lang = button.dataset.lang;
  document.documentElement.lang = lang;
  document.title = TEXT[lang].title;
  document.querySelectorAll("[data-t]").forEach(el => el.textContent = TEXT[lang][el.dataset.t]);
  $("start").hidden = true;
  $("main").hidden = false;
});

$("change").onclick = () => {
  stopCamera(); say();
  $("report").textContent = "";
  $("result").hidden = true;
  $("downloads").hidden = true;
  $("main").hidden = true;
  $("start").hidden = false;
};

function showReport(data) {
  const lines = [`${TEXT[lang].total}: ${data.total_objects}`,
    ...Object.entries(data.counts).map(([name, n]) => `${name}: ${n}`)];
  if (!data.total_objects) lines.push(TEXT[lang].none);
  lines.push(...data.warnings.map(text => `⚠ ${text}`));
  $("report").replaceChildren(...lines.map(text => {
    const p = document.createElement("p");
    p.textContent = text;
    return p;
  }));
}

async function send(blob) {
  say("wait");
  $("result").hidden = true;
  $("downloads").hidden = true;
  const form = new FormData();
  form.append("image", blob, "photo");
  form.append("lang", lang);
  $("report").textContent = "";
  try {
    const response = await fetch("/analyse", { method: "POST", body: form });
    const data = await response.json();
    if (!response.ok) return say(data.error);
    say();
    showReport(data);
    $("result").src = data.image;
    $("result").hidden = false;
    const { image, ...report } = data;
    $("saveImage").href = image;
    $("saveJson").href = "data:application/json;charset=utf-8," + encodeURIComponent(JSON.stringify(report, null, 2));
    $("downloads").hidden = false;
  } catch { say("server"); }
}

$("chooseFile").onclick = () => { stopCamera(); $("file").click(); };
$("file").onchange = () => {
  if ($("file").files[0]) send($("file").files[0]);
  $("file").value = "";
};

$("openCamera").onclick = async () => {
  stopCamera(); say();
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
    $("video").srcObject = stream;
    $("cameraBox").hidden = false;
  } catch { say("no_camera"); }
};

$("capture").onclick = () => {
  const video = $("video");
  if (!video.videoWidth) return;
  const canvas = document.createElement("canvas");
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video, 0, 0);
  stopCamera();
  canvas.toBlob(send, "image/jpeg", 0.92);
};

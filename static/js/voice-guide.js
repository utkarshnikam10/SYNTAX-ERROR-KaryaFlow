const scripts = {
  "en-IN": {
    title: "Meet your voice guide",
    intro: "Turn a spoken workshop update into production records, dispatch reservations and invoice drafts.",
    steps: [
      "Say “Open work orders” to see your jobs. To add one as an owner or supervisor, say “Create one work order.” Give the job number, customer, product, ordered units and price per unit as prompted. Review the details before you confirm.",
      "Choose your language and select Start speaking. Say your job number, how many pieces are ready and how many were rejected. Ask for dispatch or a draft invoice if needed.",
      "Read the plan. You can correct a count or cancel. Say “Yes, confirm” when the plan is right. Say “Check finished stock” to get a stock report, “Open inventory” to see it, or “Stop listening” to finish.",
    ],
    play: "Listen to guide", stop: "Stop guide", skip: "Skip", open: "Voice guide", read: "Read the steps",
    busy: "Finish the current voice turn, then play the guide.",
    unavailable: "Audio is unavailable in this browser. You can read the steps here.",
  },
  "hi-IN": {
    title: "अपने वॉइस गाइड से मिलें",
    intro: "बोलकर प्रोडक्शन दर्ज करें, डिस्पैच के लिए माल रिज़र्व करें और इनवॉइस का ड्राफ्ट बनाएँ।",
    steps: [
      "अपने जॉब देखने के लिए कहें, “वर्क ऑर्डर्स खोलो।” मालिक और सुपरवाइज़र नया जॉब जोड़ने के लिए कह सकते हैं, “नया वर्क ऑर्डर बनाओ।” पूछे जाने पर जॉब नंबर, ग्राहक, उत्पाद, ऑर्डर की मात्रा और प्रति पीस दर बताएं। जानकारी जाँचने के बाद कन्फर्म करें।",
      "अपनी भाषा चुनें और माइक दबाएँ। जॉब नंबर, बने हुए पीस और रिजेक्ट हुए पीस की संख्या बताएं। ज़रूरत हो तो डिस्पैच या इनवॉइस ड्राफ्ट भी माँगें।",
      "प्लान जाँचें। संख्या गलत हो तो सुधार बताएं या प्लान रद्द करें। सब सही हो तभी कहें, “हाँ, कन्फर्म करो।” स्टॉक जानने के लिए कहें, “चेक फिनिश स्टॉक।” माइक्रोफ़ोन रोकने के लिए कहें, “सुनना बंद करो।”",
    ],
    play: "गाइड सुनें", stop: "गाइड रोकें", skip: "छोड़ें", open: "वॉइस गाइड", read: "तरीका पढ़ें",
    busy: "पहले मौजूदा बातचीत पूरी करें, फिर गाइड सुनें।",
    unavailable: "इस ब्राउज़र में आवाज़ उपलब्ध नहीं है। आप यहाँ तरीका पढ़ सकते हैं।",
  },
};

const storageKey = "karyaflow.voiceGuide.seen";

export function initVoiceGuide(voice, language) {
  const panel = document.getElementById("voice-guide");
  const opener = document.getElementById("guide-open");
  const play = document.getElementById("guide-play");
  const skip = document.getElementById("guide-skip");
  const details = document.getElementById("guide-steps");
  const list = details.querySelector("ol");
  const status = document.getElementById("guide-status");
  let copy;
  let playing = false;
  let seen = false;
  let afterNarration;

  function localize() {
    const locale = language.value;
    copy = scripts[locale];
    panel.lang = opener.lang = locale;
    document.getElementById("guide-title").textContent = copy.title;
    document.getElementById("guide-intro").textContent = copy.intro;
    play.querySelector("span").textContent = copy.play;
    skip.textContent = copy.skip;
    opener.querySelector("span").textContent = copy.open;
    details.querySelector("summary").textContent = copy.read;
    list.replaceChildren(...copy.steps.map(text => {
      const item = document.createElement("li");
      item.textContent = text;
      return item;
    }));
    status.textContent = "";
  }

  function dismiss() {
    const restoreFocus = panel.contains(document.activeElement);
    if (playing) voice.stopPlayback();
    panel.hidden = true;
    opener.hidden = false;
    details.open = false;
    status.textContent = "";
    try { localStorage.setItem(storageKey, "1"); } catch { /* Browser storage is optional. */ }
    if (restoreFocus) opener.focus();
  }

  function finish(reason) {
    const onFinished = afterNarration;
    afterNarration = undefined;
    playing = false;
    play.querySelector("span").textContent = copy.play;
    list.querySelector("[aria-current]")?.removeAttribute("aria-current");
    if (reason === "unavailable") status.textContent = copy.unavailable;
    if (!reason) {
      dismiss();
      onFinished?.();
    }
  }

  function narrate(index) {
    playing = true;
    play.querySelector("span").textContent = copy.stop;
    list.querySelector("[aria-current]")?.removeAttribute("aria-current");
    list.children[index]?.setAttribute("aria-current", "step");
    voice.speak(index < 0 ? copy.intro : copy.steps[index], true, () => {
      if (index + 1 < copy.steps.length) narrate(index + 1);
      else finish();
    }, language.value, finish);
  }

  function playGuide(onFinished) {
    if (playing) {
      voice.stopPlayback();
      return;
    }
    if (voice.active || voice.speaking) {
      status.textContent = copy.busy;
      return;
    }
    status.textContent = "";
    details.open = true;
    afterNarration = onFinished;
    narrate(-1);
  }
  play.addEventListener("click", () => playGuide());
  skip.addEventListener("click", dismiss);
  opener.addEventListener("click", () => {
    opener.hidden = true;
    panel.hidden = false;
    play.focus();
  });
  language.addEventListener("change", () => {
    if (playing) voice.stopPlayback();
    localize();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && playing) voice.stopPlayback();
  });
  try { seen = localStorage.getItem(storageKey) === "1"; } catch { /* Show the guide on first load. */ }
  localize();
  panel.hidden = seen;
  opener.hidden = !seen;
  return playGuide;
}

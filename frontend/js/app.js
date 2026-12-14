(function () {
  "use strict";

  /* ========================================================================
     1. Translations (English & Modern Standard Arabic)
     ======================================================================== */
  const I18N = {
    en: {
      pageTitle: "Local PDF Assistant",
      appName: "Local PDF Assistant",
      appSubtitle: "Local-First Workspace",
      newConversation: "New Conversation",
      currentDocument: "Current Document",
      documents: "Documents",
      addPdf: "+ Add PDF",
      ollamaStatusTitle: "Ollama: Visual Placeholder",
      ollamaStatusDesc: "Not verified (frontend only)",
      topbarStatusPlaceholder: "Ollama: Placeholder",
      noDocumentTitle: "No document selected",
      demoBadge: "UI Demo",
      welcomeEyebrow: "Local-First PDF Question Answering",
      welcomeTitle: "Ask questions about your PDFs privately",
      welcomeDesc:
        "Inspect documents, ask focused questions, and verify answers against page-level source citations. Designed for local execution with Ollama. Currently displaying frontend demonstration data.",
      dropzoneTitle: "Drop a PDF file here, or choose from your device",
      dropzoneHint: "PDF files only • Local browser preview (no upload to external servers)",
      selectPdfBtn: "Select PDF",
      loadSampleBtn: "Load Sample Document (Demo)",
      cap1Title: "Local AI Architecture",
      cap1Text: "Built around Ollama with granite3.3:2b and qwen3-embedding:0.6b, with zero cloud dependencies.",
      cap2Title: "Inspectable Sources",
      cap2Text: "Assistant answers include a dedicated sources section displaying the PDF filename and page number.",
      cap3Title: "English & Arabic",
      cap3Text: "Clean LTR and RTL layouts tailored for clear reading in both English and Modern Standard Arabic.",
      noDocEmptyTitle: "No PDF uploaded",
      noDocEmptyText: "Upload a PDF file or load the sample document to start asking questions.",
      docsEmptyText: "No documents in this session yet. Add a PDF from above or drop one in the main panel.",
      suggestedQuestionsLabel: "Try a sample question (Demo):",
      inputLabel: "Ask a question about the current document",
      inputPlaceholderWithDoc: "Ask a question about the current PDF...",
      inputPlaceholderNoDoc: "Upload a PDF or load the sample document first...",
      send: "Send",
      composerFootnote:
        "Frontend demo only: answers and source citations are simulated locally. Backend & Ollama are not connected.",
      youLabel: "You",
      assistantLabel: "Local PDF Assistant",
      demoResponseTag: "Demo Response",
      loadingText: "Searching document context and preparing demo answer...",
      sourcesHeading: "Answer Sources",
      pageLabel: "Page",
      inspectExcerpt: "Inspect excerpt",
      hideExcerpt: "Hide excerpt",
      invalidFileError: "Please select a valid PDF file (.pdf).",
      needDocAlert: "Please upload a PDF or load the sample document before asking a question.",
      demoUploadNote: "Browser preview (UI only)",
      sampleDocBadge: "Sample Demo PDF",
      removeDocLabel: "Remove document",
      openSidebarLabel: "Open sidebar",
      closeSidebarLabel: "Close sidebar",
      uploadPdfLabel: "Upload PDF",
      sendQuestionLabel: "Send question",
      pagesSuffix: "pages",
      docReadySubtitleDemo:
        "Sample demo document is active. Ask a question below or pick one of the sample prompts.",
      docReadySubtitleUploaded:
        "File added to browser session (UI preview only). Backend extraction is not connected yet; you can still preview the chat and citation layout below.",
    },
    ar: {
      pageTitle: "مساعد PDF المحلي",
      appName: "مساعد PDF المحلي",
      appSubtitle: "بيئة عمل محلية أولاً",
      newConversation: "محادثة جديدة",
      currentDocument: "المستند الحالي",
      documents: "المستندات",
      addPdf: "+ إضافة PDF",
      ollamaStatusTitle: "Ollama: عنصر واجهة تجريبي",
      ollamaStatusDesc: "غير متصل (الواجهة فقط دون تحقق)",
      topbarStatusPlaceholder: "Ollama: عرض تجريبي فقط",
      noDocumentTitle: "لم يتم تحديد أي مستند",
      demoBadge: "واجهة تجريبية",
      welcomeEyebrow: "إجابة الأسئلة من ملفات PDF محلياً",
      welcomeTitle: "اطرح أسئلتك حول مستندات PDF بخصوصية تامة",
      welcomeDesc:
        "استعرض مستنداتك، واطرح أسئلة محددة، وتحقق من الإجابات عبر مراجع الصفحات. صُمم التطبيق للعمل محلياً عبر Ollama، ويعرض حالياً بيانات تجريبية على مستوى الواجهة فقط.",
      dropzoneTitle: "اسحب ملف PDF وأفلته هنا، أو اختر ملفاً من جهازك",
      dropzoneHint: "ملفات PDF فقط • معاينة محلية في المتصفح دون إرسال إلى أي خادم",
      selectPdfBtn: "اختيار ملف PDF",
      loadSampleBtn: "تحميل مستند تجريبي (عرض)",
      cap1Title: "بنية ذكاء اصطناعي محلية",
      cap1Text: "مصمم للعمل عبر Ollama ونموذجي granite3.3:2b وqwen3-embedding:0.6b دون أي اعتماد على السحابة.",
      cap2Title: "مصادر قابلة للمعاينة",
      cap2Text: "تتضمن إجابات المساعد قسماً مخصصاً للمصادر يعرض اسم ملف PDF ورقم الصفحة والمقتطف.",
      cap3Title: "العربية والإنجليزية",
      cap3Text: "تخطيط متكامل من اليمين إلى اليسار (RTL) ومن اليسار إلى اليمين (LTR) لقراءة واضحة ومريحة.",
      noDocEmptyTitle: "لم يتم تحميل أي مستند",
      noDocEmptyText: "قم بتحميل ملف PDF أو استخدم المستند التجريبي للبدء في طرح الأسئلة.",
      docsEmptyText: "لا توجد مستندات في هذه الجلسة بعد. أضف ملف PDF من هنا أو من منطقة الإفلات.",
      suggestedQuestionsLabel: "جرّب أحد الأسئلة المقترحة (عرض تجريبي):",
      inputLabel: "اطرح سؤالاً حول المستند الحالي",
      inputPlaceholderWithDoc: "اطرح سؤالاً حول المستند الحالي...",
      inputPlaceholderNoDoc: "قم بتحميل ملف PDF أو اختيار المستند التجريبي أولاً...",
      send: "إرسال",
      composerFootnote:
        "عرض تجريبي للواجهة فقط: الإجابات والمصادر المعروضة بيانات محاكاة محلية، والخادم الخلفي وOllama غير متصلين.",
      youLabel: "أنت",
      assistantLabel: "مساعد PDF المحلي",
      demoResponseTag: "إجابة تجريبية",
      loadingText: "جارٍ البحث في سياق المستند وصياغة إجابة تجريبية...",
      sourcesHeading: "المصادر المرجعية",
      pageLabel: "صفحة",
      inspectExcerpt: "معاينة المقتطف",
      hideExcerpt: "إخفاء المقتطف",
      invalidFileError: "يرجى اختيار ملف بصيغة PDF صالحة (.pdf).",
      needDocAlert: "يرجى تحميل ملف PDF أو استخدام المستند التجريبي قبل إرسال سؤال.",
      demoUploadNote: "معاينة محلية (واجهة فقط)",
      sampleDocBadge: "مستند تجريبي",
      removeDocLabel: "إزالة المستند",
      openSidebarLabel: "فتح القائمة الجانبية",
      closeSidebarLabel: "إغلاق القائمة الجانبية",
      uploadPdfLabel: "تحميل ملف PDF",
      sendQuestionLabel: "إرسال السؤال",
      pagesSuffix: "صفحة",
      docReadySubtitleDemo:
        "المستند التجريبي نشط الآن. اطرح سؤالاً أدناه أو اختر أحد الأسئلة المقترحة.",
      docReadySubtitleUploaded:
        "تمت إضافة الملف إلى جلسة المتصفح (معاينة واجهة فقط). لم يتم ربط استخراج النصوص بعد، ويمكنك معاينة شكل المحادثة والمصادر أدناه.",
    },
  };

  /* ========================================================================
     2. Sample Demo Document & Simulated Knowledge Entries
     ======================================================================== */
  const SAMPLE_DOC_ID = "sample-local-rag-guide";

  const SAMPLE_DOCUMENT = {
    id: SAMPLE_DOC_ID,
    name: "local_rag_architecture_guide.pdf",
    sizeLabel: "420 KB",
    pageCount: 12,
    isSample: true,
  };

  const SAMPLE_QA = {
    en: {
      suggestions: [
        "Which local models does the application use?",
        "How are source citations presented to the user?",
        "Does this system require cloud API keys?",
      ],
      topics: [
        {
          keywords: ["model", "granite", "qwen", "ollama", "embedding", "llm"],
          answer: [
            "According to the architecture specification in the sample document, the system runs entirely on local AI models served through Ollama:",
            "• Language Model (LLM): granite3.3:2b for grounded answer synthesis.",
            "• Embedding Model: qwen3-embedding:0.6b for indexing and retrieving relevant PDF chunks.",
          ],
          sources: [
            {
              filename: "local_rag_architecture_guide.pdf",
              page: 3,
              excerpt:
                "Section 2.1 — Local Runtime Stack: Inference is executed locally via Ollama using granite3.3:2b for generation and qwen3-embedding:0.6b for dense vector retrieval.",
            },
            {
              filename: "local_rag_architecture_guide.pdf",
              page: 5,
              excerpt:
                "Chunk embeddings generated by qwen3-embedding:0.6b are queried prior to prompting granite3.3:2b with the retrieved page contexts.",
            },
          ],
        },
        {
          keywords: ["source", "citation", "page", "reference", "inspect"],
          answer: [
            "Answer grounding relies on structured page-level citations displayed directly beneath each assistant response.",
            "Each source entry includes the PDF filename, the exact page number, and an inspectable text excerpt so the user can verify the statement before trusting it.",
          ],
          sources: [
            {
              filename: "local_rag_architecture_guide.pdf",
              page: 8,
              excerpt:
                "Section 4.3 — Citation Verification: Every response must expose a dedicated sources block listing the originating document filename and 1-based page index.",
            },
          ],
        },
        {
          keywords: ["cloud", "api", "key", "private", "privacy", "offline", "local"],
          answer: [
            "No cloud AI services or external API keys are required. All document parsing, vector search, and model inference are designed to stay on the user's machine.",
          ],
          sources: [
            {
              filename: "local_rag_architecture_guide.pdf",
              page: 2,
              excerpt:
                "Core Principle — Local-First Privacy: Documents never leave the local workstation; no external LLM endpoints or commercial API keys are configured.",
            },
          ],
        },
      ],
      fallbackAnswer: [
        "This is a frontend demonstration response for your question using the sample PDF.",
        "Once the FastAPI backend and Ollama RAG pipeline are connected, answers will be synthesized directly from the retrieved passages of your document.",
      ],
      fallbackSources: [
        {
          filename: "local_rag_architecture_guide.pdf",
          page: 1,
          excerpt:
            "Overview — Local PDF Assistant enables private question answering over PDF files with verifiable page-level references.",
        },
        {
          filename: "local_rag_architecture_guide.pdf",
          page: 4,
          excerpt:
            "Retrieval Pipeline — Incoming questions are embedded locally and matched against indexed PDF page segments.",
        },
      ],
    },
    ar: {
      suggestions: [
        "ما النماذج المحلية التي يعتمد عليها التطبيق؟",
        "كيف يتم عرض المصادر المرجعية أسفل الإجابات؟",
        "هل يتطلب النظام مفاتيح API سحابية؟",
      ],
      topics: [
        {
          keywords: ["نموذج", "نماذج", "granite", "qwen", "ollama", "تضمين", "محلية"],
          answer: [
            "وفقاً لمواصفات البنية المذكورة في المستند التجريبي، يعتمد التطبيق بالكامل على نماذج ذكاء اصطناعي محلية تعمل عبر Ollama:",
            "• النموذج اللغوي (LLM): granite3.3:2b لصياغة الإجابات المستندة إلى السياق.",
            "• نموذج التضمين (Embedding): qwen3-embedding:0.6b لفهرسة مقاطع PDF واسترجاعها.",
          ],
          sources: [
            {
              filename: "local_rag_architecture_guide.pdf",
              page: 3,
              excerpt:
                "القسم 2.1 — بيئة التشغيل المحلية: يتم تنفيذ الاستدلال محلياً عبر Ollama باستخدام granite3.3:2b لتوليد الإجابات وqwen3-embedding:0.6b للبحث الدلالي.",
            },
            {
              filename: "local_rag_architecture_guide.pdf",
              page: 5,
              excerpt:
                "تُستخدم متجهات النصوص المولدة عبر qwen3-embedding:0.6b لاسترجاع المقاطع الأكثر صلة قبل تمريرها إلى granite3.3:2b.",
            },
          ],
        },
        {
          keywords: ["مصدر", "مصادر", "مرجع", "صفحة", "توثيق", "معاينة"],
          answer: [
            "تُعرض المصادر المرجعية في قسم مخصص أسفل كل إجابة للمساعد لتسهيل التحقق من المعلومة.",
            "يتضمن كل مرجع اسم ملف PDF ورقم الصفحة، مع إمكانية فتح المقتطف النصي ومعاينته مباشرة.",
          ],
          sources: [
            {
              filename: "local_rag_architecture_guide.pdf",
              page: 8,
              excerpt:
                "القسم 4.3 — التحقق من المصادر: يجب أن تتضمن كل إجابة قسماً واضحاً للمراجع يذكر اسم الملف ورقم الصفحة الدقيقة.",
            },
          ],
        },
        {
          keywords: ["سحابة", "سحابية", "مفتاح", "مفاتيح", "api", "خصوصية", "محلي", "اتصال"],
          answer: [
            "لا يتطلب النظام أي خدمات ذكاء اصطناعي سحابية أو مفاتيح API خارجية؛ إذ صُممت جميع خطوات معالجة الملفات والاسترجاع والاستدلال لتعمل محلياً على جهاز المستخدم.",
          ],
          sources: [
            {
              filename: "local_rag_architecture_guide.pdf",
              page: 2,
              excerpt:
                "المبدأ الأساسي — الخصوصية المحلية: لا تغادر المستندات جهاز المستخدم مطلقاً، ولا يعتمد التطبيق على أي واجهات برمجة سحابية.",
            },
          ],
        },
      ],
      fallbackAnswer: [
        "هذه إجابة تجريبية على مستوى الواجهة فقط بالاعتماد على المستند التجريبي.",
        "عند ربط الواجهة لاحقاً بالخادم الخلفي (FastAPI) وخدمة Ollama، سيتم توليد الإجابات مباشرة من نصوص المستند المسترجعة.",
      ],
      fallbackSources: [
        {
          filename: "local_rag_architecture_guide.pdf",
          page: 1,
          excerpt:
            "نظرة عامة — يتيح مساعد PDF المحلي طرح الأسئلة حول ملفات PDF بخصوصية كاملة مع توثيق أرقام الصفحات.",
        },
        {
          filename: "local_rag_architecture_guide.pdf",
          page: 4,
          excerpt:
            "مسار الاسترجاع — يتم تحويل السؤال محلياً ومطابقته مع مقاطع صفحات المستند المفهرسة.",
        },
      ],
    },
  };

  /* ========================================================================
     3. Application State
     ======================================================================== */
  const state = {
    lang: "en",
    documents: [],
    activeDocId: null,
    // Map of docId -> array of message objects
    conversations: {},
    isGenerating: false,
    pendingTimerId: null,
  };

  /* ========================================================================
     4. DOM References
     ======================================================================== */
  const dom = {
    html: document.documentElement,
    sidebar: document.getElementById("sidebar"),
    sidebarBackdrop: document.getElementById("sidebarBackdrop"),
    sidebarOpenBtn: document.getElementById("sidebarOpenBtn"),
    sidebarCloseBtn: document.getElementById("sidebarCloseBtn"),
    newChatBtn: document.getElementById("newChatBtn"),
    sidebarUploadBtn: document.getElementById("sidebarUploadBtn"),
    currentDocContainer: document.getElementById("currentDocContainer"),
    documentsList: document.getElementById("documentsList"),
    topbarDocTitle: document.getElementById("topbarDocTitle"),
    langEnBtn: document.getElementById("langEnBtn"),
    langArBtn: document.getElementById("langArBtn"),
    conversationScroll: document.getElementById("conversationScroll"),
    welcomePanel: document.getElementById("welcomePanel"),
    docReadyPanel: document.getElementById("docReadyPanel"),
    docReadyTitle: document.getElementById("docReadyTitle"),
    docReadySubtitle: document.getElementById("docReadySubtitle"),
    suggestedQuestions: document.getElementById("suggestedQuestions"),
    messagesList: document.getElementById("messagesList"),
    pdfDropzone: document.getElementById("pdfDropzone"),
    pdfFileInput: document.getElementById("pdfFileInput"),
    browsePdfBtn: document.getElementById("browsePdfBtn"),
    loadSampleBtn: document.getElementById("loadSampleBtn"),
    dropzoneError: document.getElementById("dropzoneError"),
    composerAlert: document.getElementById("composerAlert"),
    composerForm: document.getElementById("composerForm"),
    questionInput: document.getElementById("questionInput"),
    composerAttachBtn: document.getElementById("composerAttachBtn"),
    sendBtn: document.getElementById("sendBtn"),
  };

  /* ========================================================================
     5. Helpers
     ======================================================================== */
  function t(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
  }

  function createEl(tag, options, children) {
    const node = document.createElement(tag);
    if (options) {
      if (options.className) node.className = options.className;
      if (options.text !== undefined) node.textContent = options.text;
      if (options.attrs) {
        Object.keys(options.attrs).forEach((attr) => {
          node.setAttribute(attr, options.attrs[attr]);
        });
      }
    }
    if (Array.isArray(children)) {
      children.forEach((child) => {
        if (child) node.appendChild(child);
      });
    }
    return node;
  }

  function createSvgIcon(paths, size) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("width", String(size || 16));
    svg.setAttribute("height", String(size || 16));
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "1.8");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");
    paths.forEach((spec) => {
      const shape = document.createElementNS(ns, spec.tag);
      Object.keys(spec.attrs).forEach((k) => shape.setAttribute(k, spec.attrs[k]));
      svg.appendChild(shape);
    });
    return svg;
  }

  function getFileIcon(size) {
    return createSvgIcon(
      [
        { tag: "path", attrs: { d: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" } },
        { tag: "polyline", attrs: { points: "14 2 14 8 20 8" } },
      ],
      size
    );
  }

  function getCloseIcon(size) {
    return createSvgIcon(
      [
        { tag: "line", attrs: { x1: "18", y1: "6", x2: "6", y2: "18" } },
        { tag: "line", attrs: { x1: "6", y1: "6", x2: "18", y2: "18" } },
      ],
      size
    );
  }

  function getChevronDownIcon(size) {
    return createSvgIcon(
      [{ tag: "polyline", attrs: { points: "6 9 12 15 18 9" } }],
      size
    );
  }

  function formatFileSize(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return "—";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  function getActiveDoc() {
    return state.documents.find((d) => d.id === state.activeDocId) || null;
  }

  function getActiveMessages() {
    if (!state.activeDocId) return [];
    if (!state.conversations[state.activeDocId]) {
      state.conversations[state.activeDocId] = [];
    }
    return state.conversations[state.activeDocId];
  }

  function scrollConversationToBottom() {
    requestAnimationFrame(() => {
      dom.conversationScroll.scrollTop = dom.conversationScroll.scrollHeight;
    });
  }

  /* ========================================================================
     6. Language & Direction Switching
     ======================================================================== */
  function setLanguage(lang) {
    state.lang = lang === "ar" ? "ar" : "en";
    dom.html.setAttribute("lang", state.lang);
    dom.html.setAttribute("dir", state.lang === "ar" ? "rtl" : "ltr");
    document.title = t("pageTitle");

    // Update static i18n nodes
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      const key = node.getAttribute("data-i18n");
      if (key) node.textContent = t(key);
    });

    // Update toggle buttons
    const isEn = state.lang === "en";
    dom.langEnBtn.classList.toggle("is-active", isEn);
    dom.langEnBtn.setAttribute("aria-pressed", String(isEn));
    dom.langArBtn.classList.toggle("is-active", !isEn);
    dom.langArBtn.setAttribute("aria-pressed", String(!isEn));

    // Update accessible labels
    dom.sidebarOpenBtn.setAttribute("aria-label", t("openSidebarLabel"));
    dom.sidebarCloseBtn.setAttribute("aria-label", t("closeSidebarLabel"));
    dom.composerAttachBtn.setAttribute("aria-label", t("uploadPdfLabel"));
    dom.composerAttachBtn.setAttribute("title", t("uploadPdfLabel"));
    dom.sendBtn.setAttribute("aria-label", t("sendQuestionLabel"));

    renderAll();
  }

  /* ========================================================================
     7. Document Management (Frontend Session Demo)
     ======================================================================== */
  function clearDropzoneError() {
    dom.dropzoneError.hidden = true;
    dom.dropzoneError.textContent = "";
  }

  function showDropzoneError(message) {
    dom.dropzoneError.textContent = message;
    dom.dropzoneError.hidden = false;
  }

  function clearComposerAlert() {
    dom.composerAlert.hidden = true;
    dom.composerAlert.textContent = "";
  }

  function showComposerAlert(message) {
    dom.composerAlert.textContent = message;
    dom.composerAlert.hidden = false;
  }

  function addPdfFiles(fileList) {
    clearDropzoneError();
    clearComposerAlert();

    const files = Array.from(fileList || []);
    if (!files.length) return;

    const file = files[0];
    const isPdf =
      file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");

    if (!isPdf) {
      showDropzoneError(t("invalidFileError"));
      return;
    }

    const docId = `doc-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    const newDoc = {
      id: docId,
      name: file.name,
      sizeLabel: formatFileSize(file.size),
      pageCount: null,
      isSample: false,
    };

    state.documents.unshift(newDoc);
    state.conversations[docId] = [];
    selectDocument(docId);
  }

  function loadSampleDocument() {
    clearDropzoneError();
    clearComposerAlert();

    const existing = state.documents.find((d) => d.id === SAMPLE_DOC_ID);
    if (!existing) {
      state.documents.unshift({ ...SAMPLE_DOCUMENT });
      state.conversations[SAMPLE_DOC_ID] = [];
    }
    selectDocument(SAMPLE_DOC_ID);
  }

  function selectDocument(docId) {
    cancelPendingGeneration();
    state.activeDocId = docId;
    clearComposerAlert();
    closeMobileSidebar();
    renderAll();
  }

  function removeDocument(docId) {
    if (state.activeDocId === docId) {
      cancelPendingGeneration();
    }
    state.documents = state.documents.filter((d) => d.id !== docId);
    delete state.conversations[docId];

    if (state.activeDocId === docId) {
      state.activeDocId = state.documents.length ? state.documents[0].id : null;
    }
    renderAll();
  }

  function startNewConversation() {
    cancelPendingGeneration();
    clearComposerAlert();
    clearDropzoneError();

    if (state.activeDocId) {
      state.conversations[state.activeDocId] = [];
    }
    closeMobileSidebar();
    renderAll();
    dom.questionInput.focus();
  }

  /* ========================================================================
     8. Demo Question Answering & Source Simulation
     ======================================================================== */
  function buildDemoResponse(doc, questionText) {
    const langPack = SAMPLE_QA[state.lang];

    if (!doc.isSample) {
      // Honest frontend UI demonstration for user-selected local files
      const answerParagraphs =
        state.lang === "ar"
          ? [
              `هذا عرض تجريبي للواجهة للملف "${doc.name}". لم يتم ربط استخراج نصوص PDF أو خدمة Ollama بعد.`,
              "يُظهر القسم الموجود أدناه كيف ستظهر المصادر المرجعية مع اسم الملف ورقم الصفحة فور تشغيل المسار الخلفي.",
            ]
          : [
              `This is a frontend UI preview for "${doc.name}". PDF text extraction and the Ollama RAG pipeline are not connected in this task.`,
              "The citation block below demonstrates how page-level references will appear once the backend is integrated.",
            ];

      const excerptText =
        state.lang === "ar"
          ? `مقتطف تجريبي للمعاينة من الملف (${doc.name}) — سيتم استبداله بالنص المستخرج فعلياً عند ربط الواجهة بالخادم الخلفي.`
          : `Placeholder citation excerpt for "${doc.name}" — actual extracted passage text will appear here once backend RAG is connected.`;

      return {
        paragraphs: answerParagraphs,
        sources: [
          {
            filename: doc.name,
            page: 1,
            excerpt: excerptText,
          },
        ],
      };
    }

    // Match sample document topics
    const normalized = questionText.toLowerCase();
    const matched = langPack.topics.find((topic) =>
      topic.keywords.some((kw) => normalized.includes(kw.toLowerCase()))
    );

    if (matched) {
      return {
        paragraphs: matched.answer,
        sources: matched.sources,
      };
    }

    return {
      paragraphs: langPack.fallbackAnswer,
      sources: langPack.fallbackSources,
    };
  }

  function cancelPendingGeneration() {
    if (state.pendingTimerId !== null) {
      clearTimeout(state.pendingTimerId);
      state.pendingTimerId = null;
    }
    state.isGenerating = false;

    // Remove any unfinished loading message in active conversation
    if (state.activeDocId && Array.isArray(state.conversations[state.activeDocId])) {
      state.conversations[state.activeDocId] = state.conversations[state.activeDocId].filter(
        (m) => !m.isLoading
      );
    }
  }

  function submitQuestion(rawText) {
    const text = (rawText || "").trim();
    if (!text || state.isGenerating) return;

    const activeDoc = getActiveDoc();
    if (!activeDoc) {
      showComposerAlert(t("needDocAlert"));
      return;
    }

    clearComposerAlert();
    const messages = getActiveMessages();
    const targetDocId = activeDoc.id;

    messages.push({
      id: `msg-${Date.now()}-u`,
      role: "user",
      text,
    });

    const loadingId = `msg-${Date.now()}-a`;
    messages.push({
      id: loadingId,
      role: "assistant",
      isLoading: true,
    });

    state.isGenerating = true;
    dom.questionInput.value = "";
    autoResizeTextarea();
    renderMainArea();
    updateComposerState();
    scrollConversationToBottom();

    state.pendingTimerId = setTimeout(() => {
      state.pendingTimerId = null;
      const docMessages = state.conversations[targetDocId];
      if (!docMessages) {
        state.isGenerating = false;
        updateComposerState();
        return;
      }

      const idx = docMessages.findIndex((m) => m.id === loadingId);
      const demoReply = buildDemoResponse(activeDoc, text);

      const assistantMsg = {
        id: loadingId,
        role: "assistant",
        isLoading: false,
        paragraphs: demoReply.paragraphs,
        sources: demoReply.sources,
      };

      if (idx !== -1) {
        docMessages[idx] = assistantMsg;
      } else {
        docMessages.push(assistantMsg);
      }

      state.isGenerating = false;
      renderMainArea();
      updateComposerState();
      scrollConversationToBottom();
    }, 650);
  }

  /* ========================================================================
     9. Rendering
     ======================================================================== */
  function renderCurrentDocument() {
    const container = dom.currentDocContainer;
    container.innerHTML = "";
    const activeDoc = getActiveDoc();

    if (!activeDoc) {
      const emptyBox = createEl("div", { className: "current-doc-empty" }, [
        createEl("p", { className: "current-doc-empty-title", text: t("noDocEmptyTitle") }),
        createEl("p", { className: "current-doc-empty-text", text: t("noDocEmptyText") }),
      ]);
      container.appendChild(emptyBox);
      dom.topbarDocTitle.textContent = t("noDocumentTitle");
      return;
    }

    dom.topbarDocTitle.textContent = activeDoc.name;

    const metaParts = [activeDoc.sizeLabel];
    if (activeDoc.pageCount) {
      metaParts.push(`${activeDoc.pageCount} ${t("pagesSuffix")}`);
    }
    metaParts.push(activeDoc.isSample ? t("sampleDocBadge") : t("demoUploadNote"));

    const card = createEl("div", { className: "current-doc-card" }, [
      createEl("div", { className: "current-doc-row" }, [
        createEl("div", { className: "doc-file-badge" }, [getFileIcon(16)]),
        createEl("div", { className: "current-doc-info" }, [
          createEl("p", { className: "current-doc-name", text: activeDoc.name }),
          createEl("p", { className: "current-doc-meta", text: metaParts.join(" • ") }),
        ]),
      ]),
    ]);

    container.appendChild(card);
  }

  function renderDocumentsList() {
    const list = dom.documentsList;
    list.innerHTML = "";

    if (!state.documents.length) {
      list.appendChild(
        createEl("div", { className: "documents-empty", text: t("docsEmptyText") })
      );
      return;
    }

    state.documents.forEach((doc) => {
      const isActive = doc.id === state.activeDocId;
      const item = createEl("div", {
        className: `doc-item${isActive ? " is-active" : ""}`,
        attrs: { role: "listitem" },
      });

      const subLabel = doc.isSample
        ? `${doc.sizeLabel} • ${t("sampleDocBadge")}`
        : doc.sizeLabel;

      const selectBtn = createEl(
        "button",
        {
          className: "doc-item-select",
          attrs: {
            type: "button",
            "aria-current": isActive ? "true" : "false",
          },
        },
        [
          createEl("span", { className: "doc-item-icon" }, [getFileIcon(15)]),
          createEl("span", { className: "doc-item-text" }, [
            createEl("span", { className: "doc-item-name", text: doc.name }),
            createEl("span", { className: "doc-item-sub", text: subLabel }),
          ]),
        ]
      );
      selectBtn.addEventListener("click", () => selectDocument(doc.id));

      const removeBtn = createEl(
        "button",
        {
          className: "doc-item-remove",
          attrs: {
            type: "button",
            "aria-label": `${t("removeDocLabel")}: ${doc.name}`,
            title: t("removeDocLabel"),
          },
        },
        [getCloseIcon(14)]
      );
      removeBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        removeDocument(doc.id);
      });

      item.appendChild(selectBtn);
      item.appendChild(removeBtn);
      list.appendChild(item);
    });
  }

  function renderSourceItem(source) {
    const sourceItem = createEl("div", { className: "source-item" });

    const pageText = `${t("pageLabel")} ${source.page}`;
    const inspectLabel = createEl("span", { text: t("inspectExcerpt") });
    const chevron = createEl("span", { className: "source-chevron" }, [getChevronDownIcon(14)]);

    const trigger = createEl(
      "button",
      {
        className: "source-trigger",
        attrs: { type: "button", "aria-expanded": "false" },
      },
      [
        createEl("span", { className: "source-meta" }, [
          createEl("span", { className: "source-filename", text: source.filename }),
          createEl("span", { className: "source-page-badge", text: pageText }),
        ]),
        createEl("span", { className: "source-inspect-label" }, [inspectLabel, chevron]),
      ]
    );

    const excerptWrap = createEl("div", { className: "source-excerpt" }, [
      createEl("blockquote", { className: "source-excerpt-quote", text: source.excerpt }),
    ]);
    excerptWrap.hidden = true;

    trigger.addEventListener("click", () => {
      const willOpen = excerptWrap.hidden;
      excerptWrap.hidden = !willOpen;
      sourceItem.classList.toggle("is-open", willOpen);
      trigger.setAttribute("aria-expanded", String(willOpen));
      inspectLabel.textContent = willOpen ? t("hideExcerpt") : t("inspectExcerpt");
    });

    sourceItem.appendChild(trigger);
    sourceItem.appendChild(excerptWrap);
    return sourceItem;
  }

  function renderMessage(msg) {
    if (msg.role === "user") {
      return createEl("article", { className: "message message-user" }, [
        createEl("div", { className: "message-user-bubble" }, [
          createEl("div", { className: "message-role-label" }, [
            createEl("span", { text: t("youLabel") }),
          ]),
          createEl("div", { className: "message-body" }, [
            createEl("p", { text: msg.text }),
          ]),
        ]),
      ]);
    }

    const avatar = createEl("span", { className: "assistant-avatar" }, [getFileIcon(13)]);
    const roleHeader = createEl("div", { className: "message-role-label" }, [
      avatar,
      createEl("span", { text: t("assistantLabel") }),
      createEl("span", { className: "message-demo-tag", text: t("demoResponseTag") }),
    ]);

    const card = createEl("div", { className: "message-assistant-card" }, [roleHeader]);

    if (msg.isLoading) {
      const dots = createEl("span", { className: "loading-dots", attrs: { "aria-hidden": "true" } }, [
        createEl("span"),
        createEl("span"),
        createEl("span"),
      ]);
      const loadingRow = createEl("div", { className: "loading-state" }, [
        dots,
        createEl("span", { text: t("loadingText") }),
      ]);
      card.appendChild(loadingRow);
      return createEl("article", { className: "message message-assistant" }, [card]);
    }

    const body = createEl("div", { className: "message-body" });
    (msg.paragraphs || []).forEach((p) => {
      body.appendChild(createEl("p", { text: p }));
    });
    card.appendChild(body);

    if (Array.isArray(msg.sources) && msg.sources.length > 0) {
      const sourcesList = createEl("div", { className: "sources-list" });
      msg.sources.forEach((src) => {
        sourcesList.appendChild(renderSourceItem(src));
      });

      const sourcesSection = createEl(
        "section",
        {
          className: "sources-section",
          attrs: { "aria-label": t("sourcesHeading") },
        },
        [
          createEl("div", { className: "sources-header" }, [
            createEl("h3", {
              className: "sources-title",
              text: `${t("sourcesHeading")} (${msg.sources.length})`,
            }),
          ]),
          sourcesList,
        ]
      );
      card.appendChild(sourcesSection);
    }

    return createEl("article", { className: "message message-assistant" }, [card]);
  }

  function renderMainArea() {
    const activeDoc = getActiveDoc();
    const messages = getActiveMessages();

    if (!activeDoc) {
      dom.welcomePanel.hidden = false;
      dom.docReadyPanel.hidden = true;
      dom.messagesList.hidden = true;
      return;
    }

    dom.welcomePanel.hidden = true;

    if (messages.length === 0) {
      dom.docReadyPanel.hidden = false;
      dom.messagesList.hidden = true;

      dom.docReadyTitle.textContent = activeDoc.name;
      dom.docReadySubtitle.textContent = activeDoc.isSample
        ? t("docReadySubtitleDemo")
        : t("docReadySubtitleUploaded");

      dom.suggestedQuestions.innerHTML = "";
      const suggestions = activeDoc.isSample
        ? SAMPLE_QA[state.lang].suggestions
        : [
            state.lang === "ar"
              ? "لخّص النقاط الرئيسية في هذا المستند."
              : "Summarize the key points in this document.",
          ];

      suggestions.forEach((promptText) => {
        const chip = createEl("button", {
          className: "suggestion-chip",
          text: promptText,
          attrs: { type: "button" },
        });
        chip.addEventListener("click", () => submitQuestion(promptText));
        dom.suggestedQuestions.appendChild(chip);
      });
      return;
    }

    dom.docReadyPanel.hidden = true;
    dom.messagesList.hidden = false;
    dom.messagesList.innerHTML = "";

    messages.forEach((msg) => {
      dom.messagesList.appendChild(renderMessage(msg));
    });
  }

  function updateComposerState() {
    const activeDoc = getActiveDoc();
    dom.questionInput.placeholder = activeDoc
      ? t("inputPlaceholderWithDoc")
      : t("inputPlaceholderNoDoc");

    const hasText = dom.questionInput.value.trim().length > 0;
    dom.sendBtn.disabled = state.isGenerating || !hasText;
  }

  function renderAll() {
    renderCurrentDocument();
    renderDocumentsList();
    renderMainArea();
    updateComposerState();
  }

  /* ========================================================================
     10. Responsive Sidebar Drawer & Input Mechanics
     ======================================================================== */
  function openMobileSidebar() {
    dom.sidebar.classList.add("is-open");
    dom.sidebarBackdrop.hidden = false;
    dom.sidebarOpenBtn.setAttribute("aria-expanded", "true");
    dom.sidebarCloseBtn.focus();
  }

  function closeMobileSidebar() {
    dom.sidebar.classList.remove("is-open");
    dom.sidebarBackdrop.hidden = true;
    dom.sidebarOpenBtn.setAttribute("aria-expanded", "false");
  }

  function autoResizeTextarea() {
    dom.questionInput.style.height = "auto";
    dom.questionInput.style.height = `${Math.min(dom.questionInput.scrollHeight, 150)}px`;
  }

  /* ========================================================================
     11. Event Listeners
     ======================================================================== */
  function bindEvents() {
    dom.langEnBtn.addEventListener("click", () => setLanguage("en"));
    dom.langArBtn.addEventListener("click", () => setLanguage("ar"));

    dom.sidebarOpenBtn.addEventListener("click", openMobileSidebar);
    dom.sidebarCloseBtn.addEventListener("click", closeMobileSidebar);
    dom.sidebarBackdrop.addEventListener("click", closeMobileSidebar);

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && dom.sidebar.classList.contains("is-open")) {
        closeMobileSidebar();
        dom.sidebarOpenBtn.focus();
      }
    });

    dom.newChatBtn.addEventListener("click", startNewConversation);

    const openFilePicker = () => {
      dom.pdfFileInput.value = "";
      dom.pdfFileInput.click();
    };

    dom.browsePdfBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      openFilePicker();
    });

    dom.sidebarUploadBtn.addEventListener("click", openFilePicker);
    dom.composerAttachBtn.addEventListener("click", openFilePicker);

    dom.loadSampleBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      loadSampleDocument();
    });

    dom.pdfDropzone.addEventListener("click", (e) => {
      if (e.target.closest("button")) return;
      openFilePicker();
    });

    dom.pdfDropzone.addEventListener("keydown", (e) => {
      if ((e.key === "Enter" || e.key === " ") && !e.target.closest("button")) {
        e.preventDefault();
        openFilePicker();
      }
    });

    dom.pdfDropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dom.pdfDropzone.classList.add("is-dragover");
    });

    dom.pdfDropzone.addEventListener("dragleave", () => {
      dom.pdfDropzone.classList.remove("is-dragover");
    });

    dom.pdfDropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dom.pdfDropzone.classList.remove("is-dragover");
      if (e.dataTransfer && e.dataTransfer.files) {
        addPdfFiles(e.dataTransfer.files);
      }
    });

    dom.pdfFileInput.addEventListener("change", (e) => {
      if (e.target.files && e.target.files.length) {
        addPdfFiles(e.target.files);
      }
    });

    dom.questionInput.addEventListener("input", () => {
      autoResizeTextarea();
      updateComposerState();
      if (dom.questionInput.value.trim()) {
        clearComposerAlert();
      }
    });

    dom.questionInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        submitQuestion(dom.questionInput.value);
      }
    });

    dom.composerForm.addEventListener("submit", (e) => {
      e.preventDefault();
      submitQuestion(dom.questionInput.value);
    });
  }

  /* ========================================================================
     12. Init
     ======================================================================== */
  bindEvents();
  setLanguage("en");
})();

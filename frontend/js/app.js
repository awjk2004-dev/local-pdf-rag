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
      noDocumentTitle: "No document selected",
      localBadge: "Local",
      welcomeEyebrow: "Local-First PDF Question Answering",
      welcomeTitle: "Ask questions about your PDFs privately",
      welcomeDesc:
        "Inspect documents, ask focused questions, and verify answers against page-level source citations. Designed for local execution with Ollama. Upload a PDF below to get started.",
      dropzoneTitle: "Drop a PDF file here, or choose from your device",
      dropzoneHint: "PDF files only • Processed locally by your own backend and Ollama (max 10 MB)",
      selectPdfBtn: "Select PDF",
      cap1Title: "Local AI Architecture",
      cap1Text: "Built around Ollama with granite3.3:2b and qwen3-embedding:0.6b, with zero cloud dependencies.",
      cap2Title: "Inspectable Sources",
      cap2Text: "Assistant answers include a dedicated sources section displaying the PDF filename and page number.",
      cap3Title: "English & Arabic",
      cap3Text: "Clean LTR and RTL layouts tailored for clear reading in both English and Modern Standard Arabic.",
      noDocEmptyTitle: "No PDF uploaded",
      noDocEmptyText: "Upload a PDF file to start asking questions.",
      docsEmptyText: "No document is currently loaded on the local server. Add a PDF from above or drop one in the main panel.",
      suggestedQuestionsLabel: "Try a suggested question:",
      inputLabel: "Ask a question about the current document",
      inputPlaceholderWithDoc: "Ask a question about the current PDF...",
      inputPlaceholderNoDoc: "Upload a PDF first...",
      send: "Send",
      composerFootnote:
        "Answers are generated locally by Ollama, grounded only in the uploaded document.",
      youLabel: "You",
      assistantLabel: "Local PDF Assistant",
      insufficientTag: "Insufficient information",
      errorTag: "Error",
      loadingText: "Searching the document and preparing a grounded answer...",
      sourcesHeading: "Answer Sources",
      pageLabel: "Page",
      inspectExcerpt: "Inspect excerpt",
      hideExcerpt: "Hide excerpt",
      invalidFileError: "Please select a valid PDF file (.pdf).",
      needDocAlert: "Please upload a PDF before asking a question.",
      indexedNote: "Indexed locally",
      chunksSuffix: "chunks",
      removeDocLabel: "Remove document",
      openSidebarLabel: "Open sidebar",
      closeSidebarLabel: "Close sidebar",
      uploadPdfLabel: "Upload PDF",
      sendQuestionLabel: "Send question",
      pagesSuffix: "pages",
      docReadySubtitleUploaded:
        "This document is indexed on your local server. Ask a question below or pick the suggested prompt.",
      uploadingText: "Uploading and indexing",
      processingBusy: "Please wait for the current operation to finish.",
      networkError: "Could not reach the local server. Make sure the backend is running on port 8000.",
      requestFailedPrefix: "Request failed",
      deleteFailed: "Could not remove the document from the server.",
      conversations: "Conversations",
      refresh: "Refresh",
      conversationsLoading: "Loading conversations...",
      conversationsEmpty: "No saved conversations yet.",
      conversationsLoadError: "Could not load conversations.",
      retry: "Retry",
      untitledConversation: "New conversation",
      emptyConversation: "No messages yet",
      conversationReadOnly:
        "This conversation is read-only. Upload the same PDF to continue.",
      conversationResumable: "This conversation matches the active PDF. You can continue it.",
      draftConversation: "New conversation. It will be saved when you send the first question.",
      uploadPdfToStartConversation: "Upload a PDF before starting a new conversation.",
      readOnlyComposer: "Read-only: upload the same PDF to continue this conversation.",
      deleteConversationTitle: "Delete conversation?",
      deleteConversationText:
        "This will permanently delete this conversation and its saved messages. The document will not be deleted.",
      deleteConversationLabel: "Delete conversation",
      cancel: "Cancel",
      delete: "Delete",
      deleting: "Deleting...",
      loadMore: "Load more",
      conversationLoadError: "Could not load this conversation.",
      conversationDeleted: "Conversation deleted.",
      deleteConversationFailed: "Could not delete the conversation.",
      savedConversationTag: "Saved",
      readOnlyTag: "Read-only",
      activeDocTag: "Active PDF",
      loadingConversation: "Loading conversation...",
      noActiveConversation: "Select a conversation or start a new one.",
      statusCheckingTitle: "Ollama: Checking...",
      statusCheckingDesc: "Connecting to the local server...",
      statusOkTitle: "Ollama: Connected",
      statusOkDesc: "Local models are available",
      statusDegradedTitle: "Ollama: Degraded",
      statusDegradedDesc: "Some local models are unavailable",
      statusUnreachableTitle: "Server unreachable",
      statusUnreachableDesc: "Start the backend on port 8000, then reload the page.",
      topbarChecking: "Ollama: Checking...",
      topbarOk: "Ollama: Connected",
      topbarDegraded: "Ollama: Degraded",
      topbarUnreachable: "Server unreachable",
    },
    ar: {
      pageTitle: "مساعد PDF المحلي",
      appName: "مساعد PDF المحلي",
      appSubtitle: "بيئة عمل محلية أولاً",
      newConversation: "محادثة جديدة",
      currentDocument: "المستند الحالي",
      documents: "المستندات",
      addPdf: "+ إضافة PDF",
      noDocumentTitle: "لم يتم تحديد أي مستند",
      localBadge: "محلي",
      welcomeEyebrow: "إجابة الأسئلة من ملفات PDF محلياً",
      welcomeTitle: "اطرح أسئلتك حول مستندات PDF بخصوصية تامة",
      welcomeDesc:
        "استعرض مستنداتك، واطرح أسئلة محددة، وتحقق من الإجابات عبر مراجع الصفحات. صُمم التطبيق للعمل محلياً عبر Ollama. حمّل ملف PDF أدناه للبدء.",
      dropzoneTitle: "اسحب ملف PDF وأفلته هنا، أو اختر ملفاً من جهازك",
      dropzoneHint: "ملفات PDF فقط • يُعالج محلياً عبر خادمك الخلفي وOllama (بحد أقصى 10 ميغابايت)",
      selectPdfBtn: "اختيار ملف PDF",
      cap1Title: "بنية ذكاء اصطناعي محلية",
      cap1Text: "مصمم للعمل عبر Ollama ونموذجي granite3.3:2b وqwen3-embedding:0.6b دون أي اعتماد على السحابة.",
      cap2Title: "مصادر قابلة للمعاينة",
      cap2Text: "تتضمن إجابات المساعد قسماً مخصصاً للمصادر يعرض اسم ملف PDF ورقم الصفحة والمقتطف.",
      cap3Title: "العربية والإنجليزية",
      cap3Text: "تخطيط متكامل من اليمين إلى اليسار (RTL) ومن اليسار إلى اليمين (LTR) لقراءة واضحة ومريحة.",
      noDocEmptyTitle: "لم يتم تحميل أي مستند",
      noDocEmptyText: "قم بتحميل ملف PDF للبدء في طرح الأسئلة.",
      docsEmptyText: "لا يوجد مستند محمّل حالياً على الخادم المحلي. أضف ملف PDF من هنا أو من منطقة الإفلات.",
      suggestedQuestionsLabel: "جرّب أحد الأسئلة المقترحة:",
      inputLabel: "اطرح سؤالاً حول المستند الحالي",
      inputPlaceholderWithDoc: "اطرح سؤالاً حول المستند الحالي...",
      inputPlaceholderNoDoc: "حمّل ملف PDF أولاً...",
      send: "إرسال",
      composerFootnote:
        "تُولّد الإجابات محلياً عبر Ollama، مستندة فقط إلى المستند المحمّل.",
      youLabel: "أنت",
      assistantLabel: "مساعد PDF المحلي",
      insufficientTag: "معلومات غير كافية",
      errorTag: "خطأ",
      loadingText: "جارٍ البحث في المستند وصياغة إجابة مستندة إلى المصادر...",
      sourcesHeading: "المصادر المرجعية",
      pageLabel: "صفحة",
      inspectExcerpt: "معاينة المقتطف",
      hideExcerpt: "إخفاء المقتطف",
      invalidFileError: "يرجى اختيار ملف بصيغة PDF صالحة (.pdf).",
      needDocAlert: "يرجى تحميل ملف PDF قبل إرسال سؤال.",
      indexedNote: "تمت فهرسته محلياً",
      chunksSuffix: "مقاطع",
      removeDocLabel: "إزالة المستند",
      openSidebarLabel: "فتح القائمة الجانبية",
      closeSidebarLabel: "إغلاق القائمة الجانبية",
      uploadPdfLabel: "تحميل ملف PDF",
      sendQuestionLabel: "إرسال السؤال",
      pagesSuffix: "صفحة",
      docReadySubtitleUploaded:
        "تمت فهرسة هذا المستند على خادمك المحلي. اطرح سؤالاً أدناه أو اختر السؤال المقترح.",
      uploadingText: "جارٍ تحميل الملف وفهرسته",
      processingBusy: "يرجى الانتظار حتى تنتهي العملية الحالية.",
      networkError: "تعذر الوصول إلى الخادم المحلي. تأكد أن الخادم الخلفي يعمل على المنفذ 8000.",
      requestFailedPrefix: "فشل الطلب",
      deleteFailed: "تعذر إزالة المستند من الخادم.",
      conversations: "المحادثات",
      refresh: "تحديث",
      conversationsLoading: "جارٍ تحميل المحادثات...",
      conversationsEmpty: "لا توجد محادثات محفوظة بعد.",
      conversationsLoadError: "تعذر تحميل المحادثات.",
      retry: "إعادة المحاولة",
      untitledConversation: "محادثة جديدة",
      emptyConversation: "لا توجد رسائل بعد",
      conversationReadOnly:
        "هذه المحادثة للقراءة فقط. أعد رفع نفس ملف PDF للاستكمال.",
      conversationResumable: "هذه المحادثة مرتبطة بملف PDF النشط حالياً. يمكنك الاستكمال.",
      draftConversation: "محادثة جديدة. سيتم حفظها عند إرسال أول سؤال.",
      uploadPdfToStartConversation: "حمّل ملف PDF قبل بدء محادثة جديدة.",
      readOnlyComposer: "للقراءة فقط: أعد رفع نفس ملف PDF للاستكمال.",
      deleteConversationTitle: "حذف المحادثة؟",
      deleteConversationText:
        "سيؤدي هذا إلى حذف المحادثة ورسائلها المحفوظة نهائياً. لن يتم حذف المستند.",
      deleteConversationLabel: "حذف المحادثة",
      cancel: "إلغاء",
      delete: "حذف",
      deleting: "جارٍ الحذف...",
      loadMore: "تحميل المزيد",
      conversationLoadError: "تعذر تحميل هذه المحادثة.",
      conversationDeleted: "تم حذف المحادثة.",
      deleteConversationFailed: "تعذر حذف المحادثة.",
      savedConversationTag: "محفوظة",
      readOnlyTag: "للقراءة فقط",
      activeDocTag: "PDF نشط",
      loadingConversation: "جارٍ تحميل المحادثة...",
      noActiveConversation: "اختر محادثة أو ابدأ محادثة جديدة.",
      statusCheckingTitle: "Ollama: جارٍ التحقق...",
      statusCheckingDesc: "جارٍ الاتصال بالخادم المحلي...",
      statusOkTitle: "Ollama: متصل",
      statusOkDesc: "النماذج المحلية متاحة",
      statusDegradedTitle: "Ollama: أداء ناقص",
      statusDegradedDesc: "بعض النماذج المحلية غير متاحة",
      statusUnreachableTitle: "الخادم غير متاح",
      statusUnreachableDesc: "شغّل الخادم الخلفي على المنفذ 8000 ثم أعد تحميل الصفحة.",
      topbarChecking: "Ollama: جارٍ التحقق...",
      topbarOk: "Ollama: متصل",
      topbarDegraded: "Ollama: أداء ناقص",
      topbarUnreachable: "الخادم غير متاح",
    },
  };

  /* ========================================================================
     2. Backend API Client
     ======================================================================== */
  // Primary run mode: this page is served by the backend itself on port 8000,
  // so API calls are same-origin (empty base). From any other local origin
  // (e.g. a static dev server on port 5500) calls go to the backend absolute
  // URL; the backend CORS settings explicitly allow those local dev origins.
  const API_BASE = window.location.port === "8000" ? "" : "http://127.0.0.1:8000";

  class ApiError extends Error {
    constructor(message, status, errorCode) {
      super(message);
      this.name = "ApiError";
      this.status = status || 0;
      this.errorCode = errorCode || null;
    }
  }

  function extractErrorMessage(body, status) {
    // FastAPI error shapes: {detail:{error_code,message}}, {detail:[{msg}]}, or {detail:"..."}
    if (body && typeof body === "object") {
      const detail = body.detail;
      if (detail && typeof detail === "object" && !Array.isArray(detail) && detail.message) {
        return { message: String(detail.message), errorCode: detail.error_code || null };
      }
      if (Array.isArray(detail) && detail.length) {
        return {
          message: detail.map((item) => (item && item.msg) || String(item)).join("; "),
          errorCode: "VALIDATION_ERROR",
        };
      }
      if (typeof detail === "string" && detail) {
        return { message: detail, errorCode: null };
      }
    }
    return { message: `${t("requestFailedPrefix")} (HTTP ${status})`, errorCode: null };
  }

  async function requestJson(path, options) {
    let response;
    try {
      response = await fetch(`${API_BASE}${path}`, options || {});
    } catch (err) {
      if (err && err.name === "AbortError") throw err;
      throw new ApiError(t("networkError"), 0, "NETWORK_ERROR");
    }
    let body = null;
    try {
      body = await response.json();
    } catch (err) {
      body = null;
    }
    if (!response.ok) {
      const info = extractErrorMessage(body, response.status);
      throw new ApiError(info.message, response.status, info.errorCode);
    }
    if (body === null) {
      throw new ApiError(
        `${t("requestFailedPrefix")} (HTTP ${response.status})`,
        response.status,
        "INVALID_RESPONSE"
      );
    }
    return body;
  }

  /* ========================================================================
     3. Application State
     ======================================================================== */
  const state = {
    lang: "en",
    // The backend keeps exactly one active document in memory.
    documents: [],
    activeDocId: null,

    // Persisted conversation list (from backend) and selected conversation.
    conversationsList: [],
    conversationsTotal: 0,
    conversationsOffset: 0,
    conversationsLoading: false,
    conversationsError: null,
    conversationsLoaded: false,

    selectedConversationId: null,
    selectedConversation: null, // detail payload: {conversation, document, messages}
    conversationDetailLoading: false,
    conversationDetailError: null,
    detailRequestSeq: 0,

    // Draft mode: local-only messages before the first question is saved.
    draftMode: true,
    draftMessages: [],
    draftDocumentId: null,

    // In-flight optimistic messages for the currently selected/draft context.
    pendingMessages: [],

    isGenerating: false,
    isUploading: false,
    activeRequestController: null,
    activeRequestSeq: 0,
    activeRequestContext: null, // {conversationId|null, documentId|null, requestSeq:number}

    deletingConversationId: null,
    pendingDeleteConversation: null,

    health: null,
    healthState: "checking", // checking | ok | degraded | unreachable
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
    refreshConversationsBtn: document.getElementById("refreshConversationsBtn"),
    currentDocContainer: document.getElementById("currentDocContainer"),
    documentsList: document.getElementById("documentsList"),
    conversationsList: document.getElementById("conversationsList"),
    conversationsStatus: document.getElementById("conversationsStatus"),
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
    sidebarStatusDot: document.getElementById("sidebarStatusDot"),
    statusTitle: document.getElementById("statusTitle"),
    statusDesc: document.getElementById("statusDesc"),
    topbarStatusDot: document.getElementById("topbarStatusDot"),
    topbarStatusText: document.getElementById("topbarStatusText"),
    modelTagLlm: document.getElementById("modelTagLlm"),
    modelTagEmbedding: document.getElementById("modelTagEmbedding"),
    dropzoneError: document.getElementById("dropzoneError"),
    composerAlert: document.getElementById("composerAlert"),
    conversationModeBanner: document.getElementById("conversationModeBanner"),
    composerForm: document.getElementById("composerForm"),
    questionInput: document.getElementById("questionInput"),
    composerAttachBtn: document.getElementById("composerAttachBtn"),
    sendBtn: document.getElementById("sendBtn"),
    deleteConversationDialog: document.getElementById("deleteConversationDialog"),
    deleteConversationName: document.getElementById("deleteConversationName"),
    cancelDeleteConversationBtn: document.getElementById("cancelDeleteConversationBtn"),
    confirmDeleteConversationBtn: document.getElementById("confirmDeleteConversationBtn"),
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

  function getSelectedConversationSummary() {
    if (!state.selectedConversationId) return null;
    return state.conversationsList.find((c) => c.conversation_id === state.selectedConversationId) || null;
  }

  function getSelectedConversationDocumentId() {
    if (state.selectedConversation && state.selectedConversation.conversation) {
      return state.selectedConversation.conversation.document_id;
    }
    const summary = getSelectedConversationSummary();
    return summary ? summary.document_id : null;
  }

  function isSelectedConversationResumable() {
    const activeDoc = getActiveDoc();
    const convDocId = getSelectedConversationDocumentId();
    return Boolean(activeDoc && convDocId && activeDoc.id === convDocId);
  }

  function isReadOnlySelectedConversation() {
    return Boolean(state.selectedConversationId) && !isSelectedConversationResumable();
  }

  function canAskCurrentConversation() {
    const activeDoc = getActiveDoc();
    if (!activeDoc || state.isUploading) return false;
    if (state.draftMode) return true;
    if (state.selectedConversationId) return isSelectedConversationResumable();
    return false;
  }

  function getDisplayMessages() {
    let base = [];
    if (state.selectedConversationId && state.selectedConversation) {
      base = mapConversationDetailMessages(state.selectedConversation.messages || []);
    } else if (state.draftMode) {
      base = state.draftMessages;
    }
    if (Array.isArray(state.pendingMessages) && state.pendingMessages.length) {
      return base.concat(state.pendingMessages);
    }
    return base;
  }

  function mapConversationDetailMessages(messages) {
    return (messages || [])
      .filter((msg) => {
        if (!msg || !msg.role) return false;
        if (msg.role === "user") return true;
        // Only completed assistant turns are shown; pending rows are transient
        // and must not become a second source of truth for messages.
        return msg.role === "assistant" && msg.status !== "pending";
      })
      .map((msg) => {
        if (msg.role === "user") {
          return {
            id: msg.message_id,
            role: "user",
            text: msg.content || "",
            status: msg.status || "completed",
            createdAt: msg.created_at,
          };
        }
        const sources = (msg.sources || []).map((s) => ({
          filename: s.filename,
          page: s.page_number,
          excerpt: s.excerpt,
          section: s.section || "",
          chunkIndex: s.chunk_index,
          similarityScore: s.similarity_score,
        }));
        const status = msg.status || "answered";
        return {
          id: msg.message_id,
          role: "assistant",
          status,
          text: msg.content || "",
          paragraphs: buildParagraphsFromText(msg.content || "", status),
          sources,
          tagKey:
            status === "insufficient_information"
              ? "insufficientTag"
              : status === "error"
                ? "errorTag"
                : null,
          language: msg.language,
          createdAt: msg.created_at,
        };
      });
  }

  function buildParagraphsFromText(text, status) {
    const normalized = String(text || "").trim();
    if (!normalized) return [];
    if (status === "insufficient_information" || status === "error") return [normalized];
    return normalized
      .split(/\n{2,}/)
      .map((p) => p.trim())
      .filter(Boolean);
  }

  function scrollConversationToBottom() {
    requestAnimationFrame(() => {
      dom.conversationScroll.scrollTop = dom.conversationScroll.scrollHeight;
    });
  }

  function formatDateTime(value) {
    if (!value) return "";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    try {
      return date.toLocaleTimeString(state.lang === "ar" ? "ar" : "en", {
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch (_err) {
      return date.toISOString();
    }
  }

  function conversationDisplayTitle(item) {
    const title = (item && item.title ? String(item.title) : "").trim();
    if (title) return title;
    return t("untitledConversation");
  }

  function conversationPreviewText(item) {
    // Backend list payload does not include a preview/message snippet.
    // Use safe available metadata so we do not guess fields.
    const count =
      item && typeof item.message_count === "number" && item.message_count >= 0
        ? `${item.message_count}`
        : null;
    const when = formatDateTime(item && (item.updated_at || item.created_at));
    if (count && when) return `${count} · ${when}`;
    return count || when || t("emptyConversation");
  }

  /* ========================================================================
     6. Conversation API (backend)
     ======================================================================== */
  function listConversationsApi(params) {
    const q = new URLSearchParams();
    if (params && params.documentId) q.set("document_id", params.documentId);
    if (params && Number.isFinite(params.limit)) q.set("limit", String(params.limit));
    if (params && Number.isFinite(params.offset)) q.set("offset", String(params.offset));
    const suffix = q.toString() ? `?${q.toString()}` : "";
    return requestJson(`/api/conversations${suffix}`);
  }

  function createConversationApi(documentId, title) {
    return requestJson("/api/conversations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document_id: documentId, title: title || null }),
    });
  }

  function getConversationApi(conversationId, options) {
    return requestJson(`/api/conversations/${encodeURIComponent(conversationId)}`, options || {});
  }

  function deleteConversationApi(conversationId) {
    return requestJson(`/api/conversations/${encodeURIComponent(conversationId)}`, {
      method: "DELETE",
    });
  }

  function normalizeConversationSummary(item) {
    if (!item) return null;
    return {
      conversation_id: item.conversation_id,
      document_id: item.document_id,
      title: item.title || "",
      created_at: item.created_at || null,
      updated_at: item.updated_at || null,
      message_count:
        typeof item.message_count === "number"
          ? item.message_count
          : Array.isArray(item.messages)
            ? item.messages.length
            : 0,
    };
  }

  async function loadConversations(options) {
    const opts = options || {};
    const append = Boolean(opts.append);
    const limit = Number.isFinite(opts.limit) ? opts.limit : 50;
    const offset = append ? state.conversationsOffset : 0;
    state.conversationsLoading = true;
    state.conversationsError = null;
    if (!append) {
      // keep existing list visible while refreshing, but mark loading
    }
    renderConversationsList();

    try {
      const data = await listConversationsApi({ limit, offset });
      // Backend returns conversations under `items`; keep `conversations` as a
      // defensive fallback for older payloads.
      const rows = Array.isArray(data.items)
        ? data.items
        : Array.isArray(data.conversations)
          ? data.conversations
          : [];
      const items = rows.map(normalizeConversationSummary).filter(Boolean);
      state.conversationsList = append ? state.conversationsList.concat(items) : items;
      state.conversationsTotal = Number.isFinite(data.total) ? data.total : state.conversationsList.length;
      state.conversationsOffset = state.conversationsList.length;
      state.conversationsLoaded = true;
      state.conversationsError = null;
    } catch (err) {
      if (err && err.name === "AbortError") return;
      state.conversationsError =
        err instanceof ApiError && err.errorCode === "NETWORK_ERROR"
          ? t("networkError")
          : t("conversationsLoadError");
      if (!append && !state.conversationsLoaded) {
        state.conversationsList = [];
      }
    } finally {
      state.conversationsLoading = false;
      renderConversationsList();
      renderConversationModeBanner();
    }
  }

  async function openConversationById(conversationId, options) {
    const opts = options || {};
    if (!conversationId) return;
    cancelPendingGeneration();
    const isRefreshingSelected = state.selectedConversationId === conversationId;
    state.draftMode = false;
    state.selectedConversationId = conversationId;
    // Keep already-loaded messages visible while refreshing the same conversation.
    if (!isRefreshingSelected) {
      state.selectedConversation = null;
    }
    state.pendingMessages = [];
    state.conversationDetailError = null;
    state.conversationDetailLoading = true;
    const requestSeq = ++state.detailRequestSeq;
    clearComposerAlert();
    closeMobileSidebar();
    renderAll();

    try {
      const detail = await getConversationApi(conversationId);
      if (requestSeq !== state.detailRequestSeq || state.selectedConversationId !== conversationId) {
        return; // stale response
      }
      state.selectedConversation = detail;
      state.conversationDetailLoading = false;
      state.conversationDetailError = null;

      // Keep list title/updated info fresh after a question was asked.
      if (opts.refreshList) {
        loadConversations();
      }
    } catch (err) {
      if (err && err.name === "AbortError") return;
      if (requestSeq !== state.detailRequestSeq || state.selectedConversationId !== conversationId) {
        return;
      }
      state.conversationDetailLoading = false;
      state.conversationDetailError =
        err instanceof ApiError && err.errorCode === "NETWORK_ERROR"
          ? t("networkError")
          : err instanceof ApiError
            ? err.message
            : t("conversationLoadError");
    } finally {
      if (requestSeq === state.detailRequestSeq) {
        renderAll();
      }
    }
  }

  function enterDraftMode(options) {
    const opts = options || {};
    // Bump detail sequence so stale detail loads cannot repopulate messages
    // after switching to a new draft.
    state.detailRequestSeq += 1;
    cancelPendingGeneration();
    state.draftMode = true;
    state.selectedConversationId = null;
    state.selectedConversation = null;
    state.conversationDetailError = null;
    state.conversationDetailLoading = false;
    if (opts.clearMessages) {
      state.draftMessages = [];
      state.draftDocumentId = null;
    }
    clearComposerAlert();
    renderAll();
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
     7. Document Management (Backend-backed, single active document)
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

  function setUploadingUi(isUploading) {
    state.isUploading = isUploading;
    dom.browsePdfBtn.disabled = isUploading;
    dom.sidebarUploadBtn.disabled = isUploading;
    dom.composerAttachBtn.disabled = isUploading;
    dom.pdfDropzone.classList.toggle("is-busy", isUploading);
    updateComposerState();
  }

  function docFromUploadResponse(data, fallbackFile) {
    return {
      id: data.document_id,
      name: data.filename,
      sizeBytes: data.size_bytes,
      sizeLabel: formatFileSize(data.size_bytes),
      pageCount: data.page_count || null,
      chunkCount: data.chunk_count || null,
    };
  }

  function docFromHealthMetadata(metadata) {
    return {
      id: metadata.document_id,
      name: metadata.filename,
      sizeBytes: metadata.size_bytes,
      sizeLabel: formatFileSize(metadata.size_bytes),
      pageCount: metadata.page_count || null,
      chunkCount: metadata.chunk_count || null,
    };
  }

  // Reflect the backend's single active document in the UI list.
  // Never wipes persisted conversation history; only local in-memory doc state.
  function syncActiveDocument(metadata, options) {
    const opts = options || {};
    if (!metadata || !metadata.document_id) {
      if (opts.clearIfMissing) {
        state.documents = [];
        state.activeDocId = null;
      }
      return;
    }
    const incoming = docFromHealthMetadata(metadata);
    const existing = state.documents.find((d) => d.id === incoming.id);
    if (existing) {
      Object.assign(existing, incoming);
    } else {
      state.documents = [incoming];
    }
    // A document change invalidates local-only drafts tied to another document.
    if (state.draftMode && state.draftDocumentId && state.draftDocumentId !== incoming.id) {
      state.draftMessages = [];
      state.draftDocumentId = null;
    }
    // Never let a stale health response override the document chosen by a newer upload.
    state.activeDocId = incoming.id;
    renderAll();
  }

  async function addPdfFiles(fileList) {
    clearDropzoneError();

    const files = Array.from(fileList || []);
    if (!files.length) return;

    const file = files[0];
    const isPdf =
      file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");

    if (!isPdf) {
      showDropzoneError(t("invalidFileError"));
      showComposerAlert(t("invalidFileError"));
      return;
    }

    if (state.isUploading || state.isGenerating) {
      showComposerAlert(t("processingBusy"));
      return;
    }

    cancelPendingGeneration();
    setUploadingUi(true);
    showComposerAlert(`${t("uploadingText")}: ${file.name}`);

    try {
      const formData = new FormData();
      formData.append("file", file);
      const data = await requestJson("/api/documents/upload", {
        method: "POST",
        body: formData,
      });

      const newDoc = docFromUploadResponse(data, file);
      // Backend replaces its single active in-memory document on upload.
      // Persisted history is kept; matching conversations become resumable by document_id.
      state.documents = [newDoc];
      state.activeDocId = newDoc.id;
      if (state.draftMode && state.draftDocumentId && state.draftDocumentId !== newDoc.id) {
        state.draftMessages = [];
        state.draftDocumentId = null;
      }
      clearComposerAlert();
      clearDropzoneError();
      closeMobileSidebar();
      renderAll();
      // Refresh list so titles/timestamps remain current; no history is cleared.
      loadConversations();
    } catch (err) {
      if (err && err.name === "AbortError") return;
      const message =
        err instanceof ApiError ? err.message : (err && err.message) || t("networkError");
      showComposerAlert(message);
      showDropzoneError(message);
      refreshHealth(false);
    } finally {
      setUploadingUi(false);
      if (!state.isUploading) renderAll();
    }
  }

  function selectDocument(docId) {
    cancelPendingGeneration();
    state.activeDocId = docId;
    clearComposerAlert();
    closeMobileSidebar();
    renderAll();
  }

  async function removeDocument(docId) {
    if (state.isUploading || state.isGenerating) {
      showComposerAlert(t("processingBusy"));
      return;
    }
    cancelPendingGeneration();

    try {
      // Backend only exposes deletion of its single active in-memory document.
      // Persisted history is NOT deleted.
      await requestJson("/api/documents/current", { method: "DELETE" });
    } catch (err) {
      if (err && err.name === "AbortError") return;
      showComposerAlert(
        err instanceof ApiError && err.errorCode === "NETWORK_ERROR"
          ? t("networkError")
          : t("deleteFailed")
      );
      refreshHealth(false);
      return;
    }

    state.documents = state.documents.filter((d) => d.id !== docId);
    if (state.activeDocId === docId) {
      state.activeDocId = null;
    }
    clearComposerAlert();
    renderAll();
    refreshHealth(false);
  }

  function startNewConversation() {
    cancelPendingGeneration();
    clearComposerAlert();
    clearDropzoneError();

    const activeDoc = getActiveDoc();
    if (!activeDoc) {
      // Keep history visible; just explain that asking requires an active PDF.
      enterDraftMode({ clearMessages: false });
      showComposerAlert(t("uploadPdfToStartConversation"));
      closeMobileSidebar();
      return;
    }

    // Draft lazy-create: no backend conversation is created until first question.
    enterDraftMode({ clearMessages: true });
    state.draftDocumentId = activeDoc.id;
    closeMobileSidebar();
    dom.questionInput.focus();
  }

  /* ========================================================================
     8. Grounded Question Answering via POST /api/chat/ask
     ======================================================================== */
  function cancelPendingGeneration() {
    if (state.activeRequestController) {
      state.activeRequestController.abort();
      state.activeRequestController = null;
    }
    state.activeRequestContext = null;
    state.isGenerating = false;
    // Drop transient optimistic/loading messages only; persisted history stays intact.
    state.pendingMessages = [];
  }

  function splitAnswerParagraphs(answerText) {
    return String(answerText || "")
      .split(/\n{2,}/)
      .map((part) => part.trim())
      .filter(Boolean);
  }

  function mapChatSources(data, activeDoc) {
    const filename =
      (data && data.retrieval && data.retrieval.filename) || (activeDoc && activeDoc.name) || "";
    if (!data || !Array.isArray(data.sources)) return [];
    return data.sources.map((src) => ({
      filename,
      page: src.page_number,
      excerpt: src.excerpt,
      chunkIndex: src.chunk_index,
    }));
  }

  function isCurrentRequest(requestSeq, context) {
    return (
      state.activeRequestSeq === requestSeq &&
      state.activeRequestContext &&
      state.activeRequestContext.requestSeq === requestSeq &&
      state.activeRequestContext.conversationId === context.conversationId &&
      state.activeRequestContext.documentId === context.documentId &&
      state.activeRequestContext.mode === context.mode
    );
  }

  async function submitQuestion(rawText) {
    const text = (rawText || "").trim();
    if (!text || state.isGenerating || state.isUploading) return;

    const activeDoc = getActiveDoc();
    if (!activeDoc) {
      showComposerAlert(t("needDocAlert"));
      return;
    }

    // Read-only guard: saved conversation selected but active PDF does not match.
    if (state.selectedConversationId && !isSelectedConversationResumable()) {
      showComposerAlert(t("readOnlyComposer"));
      updateComposerState();
      return;
    }

    clearComposerAlert();

    // Capture context at send time.
    const mode = state.draftMode ? "draft" : "saved";
    const selectedConversationIdAtSend = state.selectedConversationId;
    const targetDocId = activeDoc.id;
    // If a draft was started for a different active document, do not reuse it.
    if (mode === "draft" && state.draftDocumentId && state.draftDocumentId !== targetDocId) {
      state.draftMessages = [];
    }
    const requestSeq = ++state.activeRequestSeq;
    const context = {
      requestSeq,
      mode,
      conversationId: selectedConversationIdAtSend || null,
      documentId: targetDocId,
    };

    const loadingId = `pending-${Date.now()}-a`;
    const userPending = {
      id: `pending-${Date.now()}-u`,
      role: "user",
      text,
      status: "pending",
    };
    const assistantPending = {
      id: loadingId,
      role: "assistant",
      isLoading: true,
      status: "pending",
    };

    // Show optimistic messages only in the current visible context.
    state.pendingMessages = [userPending, assistantPending];
    state.isGenerating = true;
    state.activeRequestContext = context;
    dom.questionInput.value = "";
    autoResizeTextarea();
    renderMainArea();
    updateComposerState();
    scrollConversationToBottom();

    const controller = new AbortController();
    state.activeRequestController = controller;

    const replacePendingAssistant = (assistantMsg) => {
      if (!isCurrentRequest(requestSeq, context)) return;
      state.pendingMessages = [userPending, assistantMsg];
      renderMainArea();
      scrollConversationToBottom();
    };

    try {
      let conversationIdForAsk = selectedConversationIdAtSend;

      // Draft lazy-create: create conversation record only on first question.
      if (mode === "draft") {
        const created = await createConversationApi(targetDocId, null);
        if (!isCurrentRequest(requestSeq, context)) return;
        const createdConversation = created && created.conversation;
        if (!createdConversation || !createdConversation.conversation_id) {
          throw new ApiError(t("requestFailedPrefix"), 0, "INVALID_RESPONSE");
        }
        conversationIdForAsk = createdConversation.conversation_id;
        // Promote context to the created conversation (still same request).
        state.draftMode = false;
        state.draftMessages = [];
        state.draftDocumentId = null;
        state.selectedConversationId = conversationIdForAsk;
        state.selectedConversation = null; // will reload after ask
        // Keep the captured request context unchanged until ask completes;
        // do not mutate `context` so stale-response checks stay reliable.
        // Optimistically add to list; authoritative refresh follows.
        state.conversationsList = [
          normalizeConversationSummary(createdConversation),
          ...state.conversationsList.filter((c) => c.conversation_id !== conversationIdForAsk),
        ];
        state.conversationsTotal = Math.max(state.conversationsTotal + 1, state.conversationsList.length);
        renderConversationsList();
        renderConversationModeBanner();
      }

      // Safety: never send a question for a conversation that does not match the active doc.
      if (state.selectedConversationId && !isSelectedConversationResumable()) {
        throw new ApiError(t("readOnlyComposer"), 409, "CONVERSATION_DOCUMENT_MISMATCH");
      }

      const payload = { question: text, document_id: targetDocId };
      if (conversationIdForAsk) payload.conversation_id = conversationIdForAsk;

      const data = await requestJson("/api/chat/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
        signal: controller.signal,
      });

      if (!isCurrentRequest(requestSeq, context)) return;

      // The backend persisted the turn; reload detail to keep a single source of truth.
      const answeredConversationId = data.conversation_id || conversationIdForAsk;
      state.pendingMessages = [];
      state.activeRequestController = null;
      state.activeRequestContext = null;

      if (answeredConversationId) {
        state.selectedConversationId = answeredConversationId;
        state.draftMode = false;
        await openConversationById(answeredConversationId, { refreshList: true });
      } else {
        // Stateless fallback (should not happen in this flow), keep local draft message.
        state.draftMessages = state.draftMessages.concat([
          userPending,
          {
            id: loadingId,
            role: "assistant",
            status: data.status,
            tagKey: data.status === "insufficient_information" ? "insufficientTag" : null,
            paragraphs: splitAnswerParagraphs(data.answer),
            sources: data.status === "insufficient_information" ? [] : mapChatSources(data, activeDoc),
          },
        ]);
        renderAll();
      }
      scrollConversationToBottom();
      return;
    } catch (err) {
      if (err && err.name === "AbortError") {
        // Cancelled by user navigation/switch; pending messages already cleared.
        return;
      }
      if (!isCurrentRequest(requestSeq, context)) return;

      const message =
        err instanceof ApiError ? err.message : (err && err.message) || t("networkError");
      replacePendingAssistant({
        id: loadingId,
        role: "assistant",
        isLoading: false,
        isError: true,
        status: "error",
        tagKey: "errorTag",
        paragraphs: [message],
        sources: [],
      });
      // If the request may have created/saved something before failing in an unexpected way,
      // reload the selected conversation detail/list when we have a saved conversation.
      if (context.conversationId) {
        // Keep the visible error bubble, but also refresh detail in background.
        loadConversations();
      }
      showComposerAlert(message);
      if (err instanceof ApiError && err.status >= 400) {
        refreshHealth(
          err.errorCode === "DOCUMENT_NOT_FOUND" || err.errorCode === "NO_ACTIVE_DOCUMENT"
        );
      }
    } finally {
      if (state.activeRequestController === controller) {
        state.activeRequestController = null;
      }
      if (state.activeRequestContext && state.activeRequestContext.requestSeq === requestSeq) {
        state.activeRequestContext = null;
      }
      if (state.activeRequestSeq === requestSeq) {
        state.isGenerating = false;
      }
      // Only rerender if this request still owns the UI.
      if (requestSeq === state.activeRequestSeq) {
        renderMainArea();
        updateComposerState();
      }
    }
  }

  /* ========================================================================
     8b. Server & Ollama Health Status
     ======================================================================== */
  function renderHealthStatus() {
    const health = state.health;
    let dotClass = "";
    let titleKey = "statusCheckingTitle";
    let descKey = "statusCheckingDesc";
    let topbarKey = "topbarChecking";
    let descText = null;

    if (state.healthState === "ok" && health) {
      dotClass = "is-ok";
      titleKey = "statusOkTitle";
      descKey = "statusOkDesc";
      topbarKey = "topbarOk";
    } else if (state.healthState === "degraded" && health) {
      dotClass = "is-degraded";
      titleKey = "statusDegradedTitle";
      descKey = "statusDegradedDesc";
      topbarKey = "topbarDegraded";
      descText = health.detail || null;
    } else if (state.healthState === "unreachable") {
      dotClass = "is-error";
      titleKey = "statusUnreachableTitle";
      descKey = "statusUnreachableDesc";
      topbarKey = "topbarUnreachable";
    }

    [dom.sidebarStatusDot, dom.topbarStatusDot].forEach((dot) => {
      if (!dot) return;
      dot.classList.remove("is-ok", "is-degraded", "is-error");
      if (dotClass) dot.classList.add(dotClass);
    });
    if (dom.statusTitle) dom.statusTitle.textContent = t(titleKey);
    if (dom.statusDesc) dom.statusDesc.textContent = descText || t(descKey);
    if (dom.topbarStatusText) dom.topbarStatusText.textContent = t(topbarKey);

    if (health && health.models) {
      if (dom.modelTagLlm && health.models.llm) dom.modelTagLlm.textContent = health.models.llm;
      if (dom.modelTagEmbedding && health.models.embedding) {
        dom.modelTagEmbedding.textContent = health.models.embedding;
      }
    }
  }

  async function refreshHealth(syncDocument) {
    try {
      const data = await requestJson("/api/health");
      state.health = data;
      state.healthState = data.status === "ok" ? "ok" : "degraded";
      renderHealthStatus();
      if (syncDocument !== false) {
        if (data.active_document) {
          syncActiveDocument(data.active_document);
        } else {
          // Backend has no active in-memory document (common after restart).
          // Keep persisted conversation history; mark no active doc.
          const hadActive = Boolean(state.activeDocId);
          state.documents = [];
          state.activeDocId = null;
          if (state.draftMode) {
            state.draftMessages = [];
            state.draftDocumentId = null;
          }
          state.pendingMessages = [];
          if (hadActive) renderAll();
          else renderConversationModeBanner();
        }
      }
    } catch (err) {
      state.health = null;
      state.healthState = "unreachable";
      renderHealthStatus();
    }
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
    if (activeDoc.chunkCount) {
      metaParts.push(`${activeDoc.chunkCount} ${t("chunksSuffix")}`);
    }
    metaParts.push(t("indexedNote"));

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

      const subParts = [doc.sizeLabel];
      if (doc.pageCount) {
        subParts.push(`${doc.pageCount} ${t("pagesSuffix")}`);
      }
      const subLabel = subParts.join(" • ");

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

  function renderConversationsList() {
    const list = dom.conversationsList;
    const status = dom.conversationsStatus;
    if (!list || !status) return;
    list.innerHTML = "";
    status.innerHTML = "";
    status.className = "conversations-status";

    if (state.conversationsLoading) {
      status.textContent = t("conversationsLoading");
    } else if (state.conversationsError) {
      status.classList.add("is-error");
      status.appendChild(createEl("span", { text: state.conversationsError }));
      const retryBtn = createEl("button", {
        className: "text-btn",
        text: t("retry"),
        attrs: { type: "button" },
      });
      retryBtn.addEventListener("click", () => loadConversations());
      status.appendChild(retryBtn);
    }

    if (!state.conversationsList.length && !state.conversationsLoading) {
      list.appendChild(
        createEl("div", {
          className: "documents-empty",
          text: state.conversationsError ? t("conversationsLoadError") : t("conversationsEmpty"),
        })
      );
      return;
    }

    const activeDoc = getActiveDoc();
    state.conversationsList.forEach((conv) => {
      const isSelected = conv.conversation_id === state.selectedConversationId;
      const matchesActiveDoc = Boolean(activeDoc && activeDoc.id === conv.document_id);
      const item = createEl("div", {
        className: `doc-item conversation-item${isSelected ? " is-active" : ""}`,
        attrs: { role: "listitem" },
      });

      const selectBtn = createEl("button", {
        className: "doc-item-select conversation-item-select",
        attrs: {
          type: "button",
          "aria-pressed": String(isSelected),
          title: conversationDisplayTitle(conv),
        },
      });
      selectBtn.addEventListener("click", () => openConversationById(conv.conversation_id));

      const badge = matchesActiveDoc
        ? createEl("span", { className: "conversation-badge is-active-doc", text: t("activeDocTag") })
        : createEl("span", { className: "conversation-badge", text: t("readOnlyTag") });

      selectBtn.appendChild(
        createEl("span", { className: "doc-item-icon" }, [getFileIcon(15)])
      );
      selectBtn.appendChild(
        createEl("span", { className: "doc-item-text" }, [
          createEl("span", { className: "doc-item-name", text: conversationDisplayTitle(conv) }),
          createEl("span", { className: "doc-item-sub", text: conversationPreviewText(conv) }),
          createEl("span", { className: "conversation-badges" }, [badge]),
        ])
      );

      const deleteBtn = createEl(
        "button",
        {
          className: "doc-item-remove",
          attrs: {
            type: "button",
            "aria-label": t("deleteConversationLabel"),
            title: t("deleteConversationLabel"),
          },
        },
        [getCloseIcon(14)]
      );
      deleteBtn.disabled = state.deletingConversationId === conv.conversation_id;
      deleteBtn.addEventListener("click", (event) => {
        event.stopPropagation();
        promptDeleteConversation(conv);
      });

      item.appendChild(selectBtn);
      item.appendChild(deleteBtn);
      list.appendChild(item);
    });

    if (state.conversationsOffset < state.conversationsTotal && !state.conversationsLoading) {
      const moreWrap = createEl("div", { className: "conversations-more" });
      const moreBtn = createEl("button", {
        className: "text-btn",
        text: t("loadMore"),
        attrs: { type: "button" },
      });
      moreBtn.addEventListener("click", () => loadConversations({ append: true }));
      moreWrap.appendChild(moreBtn);
      list.appendChild(moreWrap);
    }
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
    const roleHeaderChildren = [
      avatar,
      createEl("span", { text: t("assistantLabel") }),
    ];
    const tagText = msg.tagKey ? t(msg.tagKey) : msg.tagText;
    if (tagText) {
      roleHeaderChildren.push(
        createEl("span", {
          className: `message-demo-tag${msg.isError || msg.status === "error" ? " is-error" : ""}`,
          text: tagText,
        })
      );
    }
    const roleHeader = createEl("div", { className: "message-role-label" }, roleHeaderChildren);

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

  function renderConversationModeBanner() {
    const banner = dom.conversationModeBanner;
    if (!banner) return;
    let message = "";
    let kind = "";

    if (state.conversationDetailLoading && state.selectedConversationId) {
      message = t("loadingConversation");
      kind = "is-info";
    } else if (state.conversationDetailError) {
      message = state.conversationDetailError;
      kind = "is-error";
    } else if (state.selectedConversationId) {
      if (isReadOnlySelectedConversation()) {
        message = t("conversationReadOnly");
        kind = "is-warning";
      } else if (isSelectedConversationResumable()) {
        message = t("conversationResumable");
        kind = "is-info";
      }
    } else if (state.draftMode && getActiveDoc()) {
      message = t("draftConversation");
      kind = "is-info";
    } else if (state.draftMode) {
      message = t("noActiveConversation");
      kind = "is-info";
    }

    if (!message) {
      banner.hidden = true;
      banner.textContent = "";
      banner.className = "composer-alert composer-alert-banner";
      return;
    }

    banner.textContent = message;
    banner.className = `composer-alert composer-alert-banner ${kind}`.trim();
    banner.hidden = false;
  }

  function renderMainArea() {
    const messages = getDisplayMessages();

    if (state.conversationDetailLoading && state.selectedConversationId && !messages.length) {
      dom.welcomePanel.hidden = true;
      dom.docReadyPanel.hidden = true;
      dom.messagesList.hidden = false;
      dom.messagesList.innerHTML = "";
      dom.messagesList.appendChild(
        createEl("div", { className: "documents-empty", text: t("loadingConversation") })
      );
      scrollConversationToBottom();
      return;
    }

    if (!messages.length) {
      const activeDoc = getActiveDoc();
      if (!activeDoc && !state.selectedConversationId) {
        dom.welcomePanel.hidden = false;
        dom.docReadyPanel.hidden = true;
        dom.messagesList.hidden = true;
        return;
      }

      dom.welcomePanel.hidden = true;
      dom.docReadyPanel.hidden = false;
      dom.messagesList.hidden = true;

      const title = state.selectedConversation
        ? conversationDisplayTitle(state.selectedConversation.conversation || {})
        : activeDoc
          ? activeDoc.name
          : t("noActiveConversation");
      dom.docReadyTitle.textContent = title;
      dom.docReadySubtitle.textContent = t("emptyConversation");

      dom.suggestedQuestions.innerHTML = "";
      const canAsk = canAskCurrentConversation();
      const suggestions = canAsk
        ? [
            state.lang === "ar"
              ? "لخّص النقاط الرئيسية في هذا المستند."
              : "Summarize the key points in this document.",
          ]
        : [];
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

    dom.welcomePanel.hidden = true;
    dom.docReadyPanel.hidden = true;
    dom.messagesList.hidden = false;
    dom.messagesList.innerHTML = "";

    messages.forEach((msg) => {
      dom.messagesList.appendChild(renderMessage(msg));
    });
  }

  function updateComposerState() {
    const activeDoc = getActiveDoc();
    const readOnly = Boolean(state.selectedConversationId) && !isSelectedConversationResumable();

    if (readOnly) {
      dom.questionInput.placeholder = t("readOnlyComposer");
    } else {
      dom.questionInput.placeholder = activeDoc
        ? t("inputPlaceholderWithDoc")
        : t("inputPlaceholderNoDoc");
    }

    const hasText = dom.questionInput.value.trim().length > 0;
    dom.questionInput.disabled = readOnly || state.isGenerating || state.isUploading;
    dom.questionInput.readOnly = readOnly;
    dom.composerAttachBtn.disabled = readOnly || state.isUploading || state.isGenerating;
    dom.sendBtn.disabled =
      readOnly || state.isGenerating || state.isUploading || !hasText || !activeDoc;
  }

  function renderAll() {
    renderCurrentDocument();
    renderDocumentsList();
    renderConversationsList();
    renderMainArea();
    renderConversationModeBanner();
    updateComposerState();
    renderHealthStatus();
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
     10b. Conversation Delete Confirmation
     ======================================================================== */
  function promptDeleteConversation(item) {
    if (!item || !item.conversation_id) return;
    if (state.deletingConversationId) {
      showComposerAlert(t("processingBusy"));
      return;
    }
    state.pendingDeleteConversation = item;
    if (dom.deleteConversationName) {
      dom.deleteConversationName.textContent = conversationDisplayTitle(item);
    }
    if (dom.deleteConversationDialog && typeof dom.deleteConversationDialog.showModal === "function") {
      dom.deleteConversationDialog.showModal();
    } else {
      // Fallback for browsers without dialog support: explicit confirm.
      if (window.confirm(`${t("deleteConversationTitle")}\n${conversationDisplayTitle(item)}`)) {
        deleteConversationById(item.conversation_id);
      } else {
        state.pendingDeleteConversation = null;
      }
    }
  }

  function closeDeleteDialog() {
    state.pendingDeleteConversation = null;
    if (dom.deleteConversationDialog && dom.deleteConversationDialog.open) {
      dom.deleteConversationDialog.close();
    }
  }

  async function deleteConversationById(conversationId) {
    if (!conversationId || state.deletingConversationId) return;
    state.deletingConversationId = conversationId;
    renderConversationsList();

    try {
      await deleteConversationApi(conversationId);
      state.conversationsList = state.conversationsList.filter(
        (c) => c.conversation_id !== conversationId
      );
      state.conversationsTotal = Math.max(0, state.conversationsTotal - 1);
      state.conversationsOffset = state.conversationsList.length;

      if (state.selectedConversationId === conversationId) {
        // Do not delete/replace the active document; only move UI to draft.
        const activeDoc = getActiveDoc();
        enterDraftMode({ clearMessages: true });
        if (activeDoc) {
          showComposerAlert(t("conversationDeleted"));
        }
      }
      closeDeleteDialog();
      renderAll();
      // Re-fetch authoritative list state (no local-only deletion state retained).
      loadConversations();
    } catch (err) {
      if (err && err.name === "AbortError") return;
      const message =
        err instanceof ApiError && err.errorCode === "NETWORK_ERROR"
          ? t("networkError")
          : t("deleteConversationFailed");
      showComposerAlert(message);
      closeDeleteDialog();
      // Keep item in list on failure; refresh from backend.
      loadConversations();
    } finally {
      state.deletingConversationId = null;
      renderConversationsList();
    }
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

    if (dom.refreshConversationsBtn) {
      dom.refreshConversationsBtn.addEventListener("click", () => loadConversations());
    }

    if (dom.cancelDeleteConversationBtn) {
      dom.cancelDeleteConversationBtn.addEventListener("click", closeDeleteDialog);
    }

    if (dom.confirmDeleteConversationBtn) {
      dom.confirmDeleteConversationBtn.addEventListener("click", () => {
        const pending = state.pendingDeleteConversation;
        if (!pending) return;
        const label = dom.confirmDeleteConversationBtn;
        const originalText = label.textContent;
        label.textContent = t("deleting");
        label.disabled = true;
        Promise.resolve(deleteConversationById(pending.conversation_id)).finally(() => {
          label.textContent = originalText;
          label.disabled = false;
        });
      });
    }

    if (dom.deleteConversationDialog) {
      dom.deleteConversationDialog.addEventListener("cancel", () => {
        state.pendingDeleteConversation = null;
      });
      dom.deleteConversationDialog.addEventListener("close", () => {
        state.pendingDeleteConversation = null;
      });
    }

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
  // Load persisted conversation history even when no PDF is active in memory.
  loadConversations();
  refreshHealth(true);
  window.setInterval(() => refreshHealth(false), 30000);
})();

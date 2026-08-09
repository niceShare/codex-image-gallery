const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

const elements = {
  gallery: $("#galleryGrid"),
  empty: $("#emptyState"),
  error: $("#errorState"),
  errorText: $("#errorText"),
  emptyTitle: $("#emptyTitle"),
  emptyText: $("#emptyText"),
  viewTitle: $("#viewTitle"),
  resultSummary: $("#resultSummary"),
  librarySummary: $("#librarySummary"),
  allCount: $("#allCount"),
  favoriteCount: $("#favoriteCount"),
  trashCount: $("#trashCount"),
  categoryList: $("#categoryList"),
  clearCategory: $("#clearCategory"),
  search: $("#searchInput"),
  searchShortcut: $(".search-wrap kbd"),
  timeline: $("#timelineButton"),
  promptFilter: $("#promptFilter"),
  sort: $("#sortSelect"),
  density: $("#densitySelect"),
  theme: $("#themeButton"),
  rescan: $("#rescanButton"),
  deduplicate: $("#deduplicateButton"),
  cleanVideoFrames: $("#cleanVideoFramesButton"),
  facetPanel: $("#facetPanel"),
  facetControls: $("#facetControls"),
  clearFacets: $("#clearFacetsButton"),
  rootPath: $("#rootPath"),
  characterLibraryButton: $("#characterLibraryButton"),
  characterLibraryDialog: $("#characterLibraryDialog"),
  closeCharacterLibrary: $("#closeCharacterLibrary"),
  characterLibraryForm: $("#characterLibraryForm"),
  characterLibraryRoot: $("#characterLibraryRoot"),
  characterLibraryHint: $("#characterLibraryHint"),
  characterLibraryCount: $("#characterLibraryCount"),
  characterLibraryList: $("#characterLibraryList"),
  characterLibraryEmpty: $("#characterLibraryEmpty"),
  pickCharacterLibrary: $("#pickCharacterLibrary"),
  saveCharacterLibrary: $("#saveCharacterLibrary"),
  pathSettingsButton: $("#pathSettingsButton"),
  pathSettingsDialog: $("#pathSettingsDialog"),
  closePathSettings: $("#closePathSettings"),
  scanPathList: $("#scanPathList"),
  addScanPathButton: $("#addScanPathButton"),
  scanPathForm: $("#scanPathForm"),
  scanPathFormTitle: $("#scanPathFormTitle"),
  scanPathId: $("#scanPathId"),
  scanPathLabel: $("#scanPathLabel"),
  scanPathValue: $("#scanPathValue"),
  makeDefaultPath: $("#makeDefaultPath"),
  pickScanPath: $("#pickScanPath"),
  cancelPathEdit: $("#cancelPathEdit"),
  saveScanPath: $("#saveScanPath"),
  tagManagerButton: $("#tagManagerButton"),
  tagManagerDialog: $("#tagManagerDialog"),
  closeTagManager: $("#closeTagManager"),
  tagManagerSummary: $("#tagManagerSummary"),
  tagManagerSearch: $("#tagManagerSearch"),
  tagManagerCount: $("#tagManagerCount"),
  tagManagerList: $("#tagManagerList"),
  tagManagerEmpty: $("#tagManagerEmpty"),
  tagRenameForm: $("#tagRenameForm"),
  tagRenameOriginal: $("#tagRenameOriginal"),
  tagRenameValue: $("#tagRenameValue"),
  tagRenameHint: $("#tagRenameHint"),
  cancelTagRename: $("#cancelTagRename"),
  saveTagRename: $("#saveTagRename"),
  emptyTrash: $("#emptyTrashButton"),
  activeFilters: $("#activeFilters"),
  batchBar: $("#batchBar"),
  selectAllVisible: $("#selectAllVisible"),
  selectedCount: $("#selectedCount"),
  batchSaveButton: $("#batchSaveButton"),
  batchZipButton: $("#batchZipButton"),
  batchCharacterButton: $("#batchCharacterButton"),
  batchTagButton: $("#batchTagButton"),
  batchDeleteButton: $("#batchDeleteButton"),
  clearSelectionButton: $("#clearSelectionButton"),
  batchTagDialog: $("#batchTagDialog"),
  batchTagForm: $("#batchTagForm"),
  batchTagSummary: $("#batchTagSummary"),
  batchTagInput: $("#batchTagInput"),
  cancelBatchTag: $("#cancelBatchTag"),
  saveBatchTags: $("#saveBatchTags"),
  batchExportDialog: $("#batchExportDialog"),
  batchExportForm: $("#batchExportForm"),
  batchExportTitle: $("#batchExportTitle"),
  batchExportSummary: $("#batchExportSummary"),
  batchExportPath: $("#batchExportPath"),
  batchExportStatus: $("#batchExportStatus"),
  batchExportStatusTitle: $("#batchExportStatusTitle"),
  batchExportStatusText: $("#batchExportStatusText"),
  pickBatchExportPath: $("#pickBatchExportPath"),
  cancelBatchExport: $("#cancelBatchExport"),
  runBatchExport: $("#runBatchExport"),
  characterAssignDialog: $("#characterAssignDialog"),
  characterAssignForm: $("#characterAssignForm"),
  characterAssignTitle: $("#characterAssignTitle"),
  characterAssignSummary: $("#characterAssignSummary"),
  characterNameInput: $("#characterNameInput"),
  characterOptions: $("#characterOptions"),
  characterAssignNote: $("#characterAssignNote"),
  characterAssignStatus: $("#characterAssignStatus"),
  characterAssignStatusTitle: $("#characterAssignStatusTitle"),
  characterAssignStatusText: $("#characterAssignStatusText"),
  cancelCharacterAssign: $("#cancelCharacterAssign"),
  runCharacterAssign: $("#runCharacterAssign"),
  sentinel: $("#loadMoreSentinel"),
  preview: $("#previewDialog"),
  previewStage: $("#previewStage"),
  previewImage: $("#previewImage"),
  previewLoading: $("#previewLoading"),
  previous: $("#previousImage"),
  next: $("#nextImage"),
  detailCategory: $("#detailCategory"),
  detailName: $("#detailName"),
  detailFavorite: $("#detailFavorite"),
  detailDimensions: $("#detailDimensions"),
  detailSize: $("#detailSize"),
  detailDate: $("#detailDate"),
  detailTags: $("#detailTags"),
  detailAutoTags: $("#detailAutoTags"),
  editTags: $("#editTagsButton"),
  tagForm: $("#tagForm"),
  tagInput: $("#tagInput"),
  cancelTagEdit: $("#cancelTagEdit"),
  saveTags: $("#saveTagsButton"),
  detailPrompt: $("#detailPrompt"),
  detailPath: $("#detailPath"),
  copyPrompt: $("#copyPrompt"),
  assignCharacter: $("#assignCharacterButton"),
  reveal: $("#revealButton"),
  delete: $("#deleteButton"),
  zoomLabel: $("#zoomLabel"),
  confirm: $("#confirmDialog"),
  confirmTitle: $("#confirmTitle"),
  confirmText: $("#confirmText"),
  confirmAction: $("#confirmAction"),
  toastRegion: $("#toastRegion"),
};

const state = {
  view: "all",
  items: [],
  categories: [],
  facets: [],
  facetFilters: new Map(),
  folderTree: [],
  folderRootId: "",
  folderPath: "",
  folderLabel: "",
  expandedFolders: new Set(),
  knownFolderRoots: new Set(),
  selectedKeys: new Set(),
  total: 0,
  libraryTotal: 0,
  favoriteCount: 0,
  trashCount: 0,
  totalSizeLabel: "0 B",
  paths: [],
  characterLibrary: { configured: false, root: "", exists: false, items: [], total: 0 },
  characterAssignKeys: [],
  pendingCharacterAssignment: null,
  offset: 0,
  limit: 60,
  query: "",
  category: "",
  promptOnly: false,
  timelineMode: false,
  sort: "newest",
  loading: false,
  scanning: false,
  scanWarnings: [],
  scanPollTimer: 0,
  exhausted: false,
  requestId: 0,
  previewItem: null,
  zoom: 1,
  panX: 0,
  panY: 0,
  dragging: false,
  dragStartX: 0,
  dragStartY: 0,
  panStartX: 0,
  panStartY: 0,
  managedTags: [],
  batchExportMode: "copy",
};

function urlFor(endpoint, values) {
  return `${endpoint}?${new URLSearchParams(values).toString()}`;
}

function thumbUrl(item) {
  return urlFor("/api/thumb", { key: item.key, size: "560", v: item.fileVersion || item.modifiedAt || "" });
}

function mediaUrl(item) {
  return urlFor("/api/media", { key: item.key, v: item.fileVersion || item.modifiedAt || "" });
}

function trashThumbUrl(item) {
  return urlFor("/api/trash/thumb", { id: item.id, v: item.deletedAt || "" });
}

async function api(endpoint, options = {}) {
  const response = await fetch(endpoint, {
    ...options,
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  let value;
  try {
    value = await response.json();
  } catch {
    value = null;
  }
  if (!response.ok) {
    throw new Error(value?.error || `请求失败 (${response.status})`);
  }
  return value;
}

function formatDate(value, withTime = false) {
  if (!value) return "未知";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    ...(withTime ? { hour: "2-digit", minute: "2-digit" } : {}),
  }).format(date);
}

function toast(message, isError = false) {
  const openDialogs = $$('dialog[open]');
  const toastHost = openDialogs.at(-1) || document.body;
  if (elements.toastRegion.parentElement !== toastHost) toastHost.append(elements.toastRegion);
  const node = document.createElement("div");
  node.className = `toast${isError ? " is-error" : ""}`;
  node.textContent = message;
  elements.toastRegion.append(node);
  window.setTimeout(() => node.remove(), 3200);
}

function showSkeletons(count = 14) {
  elements.gallery.replaceChildren();
  for (let index = 0; index < count; index += 1) {
    const card = document.createElement("div");
    card.className = "skeleton-card";
    card.innerHTML = `
      <div class="skeleton-media"></div>
      <div class="skeleton-body">
        <div class="skeleton-line"></div>
        <div class="skeleton-line short"></div>
      </div>`;
    elements.gallery.append(card);
  }
}

function setLoading(isLoading, reset = false) {
  state.loading = isLoading;
  elements.gallery.setAttribute("aria-busy", String(isLoading));
  if (isLoading && reset) showSkeletons();
}

function updateGlobalStats(payload) {
  state.scanning = payload.scanning ?? false;
  state.scanWarnings = payload.scanWarnings ?? state.scanWarnings;
  state.libraryTotal = payload.libraryTotal ?? state.libraryTotal;
  state.favoriteCount = payload.favoriteCount ?? state.favoriteCount;
  state.trashCount = payload.trashCount ?? state.trashCount;
  state.totalSizeLabel = payload.totalSizeLabel ?? state.totalSizeLabel;
  state.categories = payload.categories ?? state.categories;
  if (payload.facets) {
    state.facets = payload.facets;
    renderFacetControls();
  }
  if (payload.folders) {
    for (const root of payload.folders) {
      if (!state.knownFolderRoots.has(root.id)) {
        state.knownFolderRoots.add(root.id);
        state.expandedFolders.add(root.id);
      }
    }
    state.folderTree = payload.folders;
  }
  state.paths = payload.paths ?? state.paths;
  elements.allCount.textContent = state.libraryTotal.toLocaleString("zh-CN");
  elements.favoriteCount.textContent = state.favoriteCount.toLocaleString("zh-CN");
  elements.trashCount.textContent = state.trashCount.toLocaleString("zh-CN");
  const pathCount = state.paths.length || 1;
  elements.librarySummary.textContent = `${state.libraryTotal.toLocaleString("zh-CN")} 张，${state.totalSizeLabel}，${pathCount} 个目录`;
  updateDefaultPathDisplay();
  renderFolders();
}

function facetValueLabel(identifier, value) {
  if (identifier === "time" && /^\d{4}-\d{2}$/.test(value)) {
    const [year, month] = value.split("-");
    return `${year}年${Number(month)}月`;
  }
  return value;
}

function renderFacetControls() {
  elements.facetControls.replaceChildren();
  const fragment = document.createDocumentFragment();
  for (const facet of state.facets) {
    if (!facet.values?.length) continue;
    const label = document.createElement("label");
    label.className = "facet-control";
    const title = document.createElement("span");
    title.textContent = facet.label;
    const select = document.createElement("select");
    select.dataset.facet = facet.id;
    select.setAttribute("aria-label", `按${facet.label}筛选`);
    const empty = document.createElement("option");
    empty.value = "";
    empty.textContent = `全部${facet.label}`;
    select.append(empty);
    for (const item of facet.values) {
      const option = document.createElement("option");
      option.value = item.value;
      option.textContent = `${facetValueLabel(facet.id, item.value)} · ${item.count.toLocaleString("zh-CN")}`;
      select.append(option);
    }
    select.value = state.facetFilters.get(facet.id) || "";
    select.addEventListener("change", () => {
      if (select.value) state.facetFilters.set(facet.id, select.value);
      else state.facetFilters.delete(facet.id);
      renderFacetControls();
      renderActiveFilters();
      loadImages(true);
    });
    label.append(title, select);
    fragment.append(label);
  }
  elements.facetControls.append(fragment);
  elements.clearFacets.hidden = state.facetFilters.size === 0;
}

function updateDefaultPathDisplay() {
  const defaultPath = state.paths.find((item) => item.isDefault) || state.paths[0];
  if (!defaultPath) return;
  elements.rootPath.textContent = `默认：${defaultPath.path}`;
  elements.rootPath.title = defaultPath.path;
}

function folderDisplay(item) {
  const hierarchy = item.folderPath
    ? item.folderPath.split("/").filter(Boolean).join(" / ")
    : "根目录";
  return `${item.rootLabel} / ${hierarchy}`;
}

function renderFolders() {
  elements.categoryList.replaceChildren();
  const fragment = document.createDocumentFragment();

  const renderNode = (node, depth = 0) => {
    const wrapper = document.createElement("div");
    wrapper.className = "folder-node";

    const row = document.createElement("div");
    row.className = "folder-row";
    row.style.setProperty("--folder-depth", String(depth));
    const hasChildren = node.children?.length > 0;
    const expanded = state.expandedFolders.has(node.id);

    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = `folder-toggle${hasChildren ? "" : " is-empty"}`;
    toggle.textContent = hasChildren ? (expanded ? "−" : "+") : "";
    toggle.disabled = !hasChildren;
    if (!hasChildren) toggle.tabIndex = -1;
    toggle.setAttribute("aria-label", `${expanded ? "收起" : "展开"}${node.name}`);
    toggle.setAttribute("aria-expanded", String(expanded));

    const button = document.createElement("button");
    button.type = "button";
    const active = state.folderRootId === node.rootId && state.folderPath === node.path;
    button.className = `folder-button${active ? " is-active" : ""}`;
    const hierarchy = node.path ? node.path.split("/").join(" / ") : "全部文件夹";
    button.title = `${node.name} · ${hierarchy}`;
    const label = document.createElement("span");
    label.textContent = node.name;
    const count = document.createElement("strong");
    count.textContent = node.count.toLocaleString("zh-CN");
    button.append(label, count);
    button.addEventListener("click", () => {
      if (active) {
        state.folderRootId = "";
        state.folderPath = "";
        state.folderLabel = "";
      } else {
        state.folderRootId = node.rootId;
        state.folderPath = node.path;
        const root = state.folderTree.find((candidate) => candidate.rootId === node.rootId);
        state.folderLabel = node.path
          ? `${root?.name || node.name} / ${node.path.split("/").join(" / ")}`
          : node.name;
      }
      if (state.view === "trash") switchView("all");
      else loadImages(true);
    });
    row.append(toggle, button);
    wrapper.append(row);

    if (hasChildren) {
      const children = document.createElement("div");
      children.className = "folder-children";
      children.hidden = !expanded;
      for (const child of node.children) children.append(renderNode(child, depth + 1));
      wrapper.append(children);
      toggle.addEventListener("click", () => {
        const nextExpanded = !state.expandedFolders.has(node.id);
        if (nextExpanded) state.expandedFolders.add(node.id);
        else state.expandedFolders.delete(node.id);
        toggle.textContent = nextExpanded ? "−" : "+";
        toggle.setAttribute("aria-expanded", String(nextExpanded));
        toggle.setAttribute("aria-label", `${nextExpanded ? "收起" : "展开"}${node.name}`);
        children.hidden = !nextExpanded;
      });
    }
    return wrapper;
  };

  for (const root of state.folderTree) fragment.append(renderNode(root));
  elements.categoryList.append(fragment);
  elements.clearCategory.hidden = !state.folderRootId;
}

function renderScanPaths() {
  elements.scanPathList.replaceChildren();
  for (const item of state.paths) {
    const row = document.createElement("article");
    row.className = "scan-path-item";

    const main = document.createElement("div");
    main.className = "scan-path-main";
    const titleRow = document.createElement("div");
    titleRow.className = "scan-path-title-row";
    const title = document.createElement("h3");
    title.textContent = item.label;
    title.title = item.label;
    titleRow.append(title);
    if (item.isDefault) {
      const badge = document.createElement("span");
      badge.className = "default-badge";
      badge.textContent = "默认路径";
      titleRow.append(badge);
    }
    if (!item.exists) {
      const badge = document.createElement("span");
      badge.className = "missing-badge";
      badge.textContent = "目录不可用";
      titleRow.append(badge);
    }
    if (item.warningCount) {
      const badge = document.createElement("span");
      badge.className = "warning-badge";
      badge.textContent = `${item.warningCount} 条扫描警告`;
      badge.title = item.warnings?.join("\n") || "部分目录或图片无法读取";
      titleRow.append(badge);
    }
    const value = document.createElement("p");
    value.className = "scan-path-value";
    value.textContent = item.path;
    value.title = item.path;
    const stats = document.createElement("p");
    stats.className = "scan-path-stats";
    stats.textContent = `${item.imageCount.toLocaleString("zh-CN")} 张图片，${item.sizeLabel}`;
    main.append(titleRow, value, stats);

    const actions = document.createElement("div");
    actions.className = "scan-path-actions";
    if (!item.isDefault) {
      const makeDefault = document.createElement("button");
      makeDefault.type = "button";
      makeDefault.textContent = "设为默认";
      makeDefault.addEventListener("click", () => setDefaultPath(item));
      actions.append(makeDefault);
    }
    const edit = document.createElement("button");
    edit.type = "button";
    edit.textContent = "修改";
    edit.addEventListener("click", () => showPathEditor(item));
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "delete-path-button";
    remove.textContent = "删除";
    remove.disabled = state.paths.length <= 1;
    remove.title = remove.disabled ? "至少需要保留一个扫描目录" : "删除这个扫描目录";
    remove.addEventListener("click", () => removeScanPath(item));
    actions.append(edit, remove);
    row.append(main, actions);
    elements.scanPathList.append(row);
  }
}

function showPathEditor(item = null) {
  elements.scanPathForm.hidden = false;
  elements.addScanPathButton.hidden = true;
  elements.scanPathId.value = item?.id || "";
  elements.scanPathLabel.value = item?.label || "";
  elements.scanPathValue.value = item?.path || "";
  elements.makeDefaultPath.checked = Boolean(item?.isDefault);
  elements.scanPathFormTitle.textContent = item ? "修改扫描目录" : "新增扫描目录";
  elements.saveScanPath.textContent = item ? "保存并重新扫描" : "添加并扫描";
  window.setTimeout(() => (item ? elements.scanPathLabel : elements.scanPathValue).focus(), 0);
}

function hidePathEditor() {
  elements.scanPathForm.hidden = true;
  elements.addScanPathButton.hidden = false;
  elements.scanPathForm.reset();
  elements.scanPathId.value = "";
}

async function openPathSettings() {
  try {
    const payload = await api("/api/paths");
    state.paths = payload.paths;
    renderScanPaths();
    hidePathEditor();
    elements.pathSettingsDialog.showModal();
  } catch (error) {
    toast(error.message, true);
  }
}

async function savePathSettings(event) {
  event.preventDefault();
  const itemId = elements.scanPathId.value;
  const endpoint = itemId ? "/api/paths/update" : "/api/paths/add";
  const originalLabel = elements.saveScanPath.textContent;
  elements.saveScanPath.disabled = true;
  elements.saveScanPath.textContent = "正在扫描";
  try {
    const payload = await api(endpoint, {
      method: "POST",
      body: JSON.stringify({
        id: itemId,
        label: elements.scanPathLabel.value.trim(),
        path: elements.scanPathValue.value.trim(),
        makeDefault: elements.makeDefaultPath.checked,
      }),
    });
    state.paths = payload.paths;
    renderScanPaths();
    hidePathEditor();
    updateDefaultPathDisplay();
    toast(itemId ? "扫描目录已更新" : "扫描目录已添加");
    await loadImages(true);
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.saveScanPath.disabled = false;
    elements.saveScanPath.textContent = originalLabel;
  }
}

async function setDefaultPath(item) {
  try {
    const payload = await api("/api/paths/default", {
      method: "POST",
      body: JSON.stringify({ id: item.id }),
    });
    state.paths = payload.paths;
    renderScanPaths();
    updateDefaultPathDisplay();
    toast(`“${item.label}”已设为默认扫描路径`);
    await loadImages(true);
  } catch (error) {
    toast(error.message, true);
  }
}

async function removeScanPath(item) {
  const confirmed = await askConfirm({
    title: "删除扫描目录？",
    text: `只会移除“${item.label}”的扫描配置，不会删除目录中的任何图片。`,
    actionLabel: "删除配置",
  });
  if (!confirmed) return;
  try {
    const payload = await api("/api/paths/delete", {
      method: "POST",
      body: JSON.stringify({ id: item.id }),
    });
    state.paths = payload.paths;
    renderScanPaths();
    updateDefaultPathDisplay();
    toast("扫描目录配置已删除");
    await loadImages(true);
  } catch (error) {
    toast(error.message, true);
  }
}

async function pickScanPath() {
  const original = elements.pickScanPath.textContent;
  elements.pickScanPath.disabled = true;
  elements.pickScanPath.textContent = "等待选择";
  try {
    const payload = await api("/api/paths/pick", { method: "POST", body: "{}" });
    if (!payload.cancelled && payload.path) elements.scanPathValue.value = payload.path;
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.pickScanPath.disabled = false;
    elements.pickScanPath.textContent = original;
  }
}

function renderCharacterLibrary(library = state.characterLibrary) {
  state.characterLibrary = {
    configured: Boolean(library?.configured),
    root: library?.root || "",
    exists: Boolean(library?.exists),
    items: Array.isArray(library?.items) ? library.items : [],
    total: Number(library?.total || 0),
  };
  const current = state.characterLibrary;
  elements.characterLibraryRoot.value = current.root;
  elements.characterLibraryCount.textContent = `${current.total.toLocaleString("zh-CN")} 个角色`;
  elements.characterLibraryHint.textContent = !current.configured
    ? "选择一个已存在的文件夹作为角色库。"
    : current.exists
      ? "已配置。每个一级子文件夹代表一个角色。"
      : "已配置的目录当前不可用，请重新选择。";

  elements.characterOptions.replaceChildren();
  elements.characterLibraryList.replaceChildren();
  for (const item of current.items) {
    const option = document.createElement("option");
    option.value = item.name;
    option.label = `${item.imageCount.toLocaleString("zh-CN")} 张图片`;
    elements.characterOptions.append(option);

    const row = document.createElement("div");
    row.className = "character-library-item";
    const name = document.createElement("strong");
    name.textContent = item.name;
    name.title = item.name;
    const count = document.createElement("span");
    count.textContent = `${item.imageCount.toLocaleString("zh-CN")} 张图片`;
    row.append(name, count);
    elements.characterLibraryList.append(row);
  }
  elements.characterLibraryEmpty.hidden = current.items.length > 0;
  elements.characterLibraryList.hidden = current.items.length === 0;
}

async function loadCharacterLibrary() {
  const payload = await api("/api/characters");
  renderCharacterLibrary(payload);
  return state.characterLibrary;
}

async function openCharacterLibrarySettings(preservePending = false) {
  if (!preservePending) state.pendingCharacterAssignment = null;
  try {
    await loadCharacterLibrary();
    if (!elements.characterLibraryDialog.open) elements.characterLibraryDialog.showModal();
  } catch (error) {
    toast(error.message, true);
  }
}

async function pickCharacterLibrary() {
  const original = elements.pickCharacterLibrary.textContent;
  elements.pickCharacterLibrary.disabled = true;
  elements.pickCharacterLibrary.textContent = "等待选择";
  try {
    const payload = await api("/api/paths/pick", {
      method: "POST",
      body: JSON.stringify({ purpose: "character" }),
    });
    if (!payload.cancelled && payload.path) elements.characterLibraryRoot.value = payload.path;
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.pickCharacterLibrary.disabled = false;
    elements.pickCharacterLibrary.textContent = original;
  }
}

async function saveCharacterLibrary(event) {
  event.preventDefault();
  const root = elements.characterLibraryRoot.value.trim();
  if (!root) return;
  const original = elements.saveCharacterLibrary.textContent;
  elements.saveCharacterLibrary.disabled = true;
  elements.saveCharacterLibrary.textContent = "正在保存";
  try {
    const payload = await api("/api/characters/config", {
      method: "POST",
      body: JSON.stringify({ root }),
    });
    renderCharacterLibrary(payload);
    toast("角色库已保存");
    const pending = state.pendingCharacterAssignment;
    state.pendingCharacterAssignment = null;
    if (pending) {
      elements.characterLibraryDialog.close();
      await openCharacterAssignDialog(pending.keys, pending.label);
    }
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.saveCharacterLibrary.disabled = false;
    elements.saveCharacterLibrary.textContent = original;
  }
}

function renderActiveFilters() {
  const filters = [];
  if (state.folderRootId) filters.push({ key: "folder", label: `文件夹：${state.folderLabel}` });
  if (state.query) filters.push({ key: "query", label: `搜索：${state.query}` });
  if (state.promptOnly) filters.push({ key: "prompt", label: "有提示词" });
  for (const [identifier, value] of state.facetFilters) {
    const facet = state.facets.find((item) => item.id === identifier);
    filters.push({
      key: `facet:${identifier}`,
      facet: identifier,
      label: `${facet?.label || identifier}：${facetValueLabel(identifier, value)}`,
    });
  }
  elements.activeFilters.replaceChildren();
  for (const filter of filters) {
    const token = document.createElement("span");
    token.className = "filter-token";
    const label = document.createElement("span");
    label.textContent = filter.label;
    const close = document.createElement("button");
    close.type = "button";
    close.textContent = "×";
    close.setAttribute("aria-label", `移除${filter.label}`);
    close.addEventListener("click", () => {
      if (filter.key === "folder") {
        state.folderRootId = "";
        state.folderPath = "";
        state.folderLabel = "";
      }
      if (filter.key === "query") {
        state.query = "";
        elements.search.value = "";
      }
      if (filter.key === "prompt") {
        state.promptOnly = false;
        elements.promptFilter.setAttribute("aria-pressed", "false");
      }
      if (filter.facet) {
        state.facetFilters.delete(filter.facet);
        renderFacetControls();
      }
      loadImages(true);
    });
    token.append(label, close);
    elements.activeFilters.append(token);
  }
  elements.activeFilters.hidden = filters.length === 0 || state.view === "trash";
}

function updateViewHeading() {
  const titles = {
    all: state.timelineMode ? "图片时间线" : state.folderLabel || "全部图片",
    favorites: "我的收藏",
    trash: "回收站",
  };
  elements.viewTitle.textContent = titles[state.view];
  elements.emptyTrash.hidden = state.view !== "trash" || state.items.length === 0;
  elements.promptFilter.disabled = state.view === "trash";
  elements.timeline.disabled = state.view === "trash";
  elements.sort.disabled = state.view === "trash";
  elements.facetPanel.hidden = state.view === "trash";
  $$(".nav-button").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.view === state.view);
  });
}

function updateResultSummary() {
  if (state.view === "trash") {
    elements.resultSummary.textContent = state.total
      ? `${state.total.toLocaleString("zh-CN")} 张图片，可恢复或永久删除`
      : "删除的图片会先保存在这里";
    return;
  }
  const visible = state.items.length;
  elements.resultSummary.textContent = state.total
    ? `找到 ${state.total.toLocaleString("zh-CN")} 张，已显示 ${visible.toLocaleString("zh-CN")} 张`
    : "没有符合条件的图片";
}

function showEmptyIfNeeded() {
  const isEmpty = !state.loading && state.items.length === 0;
  elements.empty.hidden = !isEmpty;
  elements.gallery.hidden = isEmpty;
  if (!isEmpty) return;
  if (state.view === "favorites") {
    elements.emptyTitle.textContent = "还没有收藏图片";
    elements.emptyText.textContent = "点一下图片右上角的爱心，就能在这里快速找到。";
  } else if (state.view === "trash") {
    elements.emptyTitle.textContent = "回收站是空的";
    elements.emptyText.textContent = "从图库删除的图片会先移动到这里，不会立即永久删除。";
  } else {
    elements.emptyTitle.textContent = "没有找到图片";
    elements.emptyText.textContent = "换一个关键词或文件夹试试。";
  }
  $("#resetFiltersButton").hidden = state.view === "trash";
}

function cardBase(item) {
  const card = document.createElement("article");
  card.className = "image-card";
  card.dataset.id = item.id;
  card.tabIndex = 0;
  card.setAttribute("role", "button");
  card.setAttribute("aria-label", `查看 ${item.name}`);

  const media = document.createElement("div");
  media.className = "card-media";
  const image = document.createElement("img");
  image.loading = "lazy";
  image.decoding = "async";
  image.alt = item.stem || item.name;
  image.src = thumbUrl(item);
  image.addEventListener("load", () => image.classList.add("is-loaded"), { once: true });
  image.addEventListener("error", () => {
    if (image.dataset.fallback) return;
    image.dataset.fallback = "1";
    image.src = mediaUrl(item);
  });
  media.append(image);
  card.append(media);
  return { card, media };
}

function renderCardTags(container, tags = []) {
  container.replaceChildren();
  const visibleTags = tags.slice(0, 2);
  for (const tag of visibleTags) {
    const chip = document.createElement("span");
    chip.textContent = tag;
    chip.title = tag;
    container.append(chip);
  }
  if (tags.length > visibleTags.length) {
    const more = document.createElement("span");
    more.textContent = `+${tags.length - visibleTags.length}`;
    more.title = `还有 ${tags.length - visibleTags.length} 个标签`;
    container.append(more);
  }
  container.hidden = tags.length === 0;
}

function renderBatchBar() {
  const availableKeys = new Set(state.items.map((item) => item.key).filter(Boolean));
  for (const key of [...state.selectedKeys]) {
    if (!availableKeys.has(key)) state.selectedKeys.delete(key);
  }
  const count = state.selectedKeys.size;
  const selectableCount = availableKeys.size;
  elements.batchBar.hidden = state.view === "trash" || selectableCount === 0;
  elements.selectedCount.textContent = `已选 ${count.toLocaleString("zh-CN")} 张`;
  elements.batchSaveButton.disabled = count === 0;
  elements.batchZipButton.disabled = count === 0;
  elements.batchCharacterButton.disabled = count === 0;
  elements.batchTagButton.disabled = count === 0;
  elements.batchDeleteButton.disabled = count === 0;
  elements.clearSelectionButton.disabled = count === 0;
  elements.selectAllVisible.checked = selectableCount > 0 && count === selectableCount;
  elements.selectAllVisible.indeterminate = count > 0 && count < selectableCount;
}

function setItemSelected(item, selected) {
  if (!item?.key) return;
  if (selected) state.selectedKeys.add(item.key);
  else state.selectedKeys.delete(item.key);
  const card = elements.gallery.querySelector(`[data-id="${item.id}"]`);
  card?.classList.toggle("is-selected", selected);
  const checkbox = card?.querySelector(".card-select input");
  if (checkbox) checkbox.checked = selected;
  renderBatchBar();
}

function clearSelection(updateCards = true) {
  state.selectedKeys.clear();
  if (updateCards) {
    $$(".image-card.is-selected", elements.gallery).forEach((card) => {
      card.classList.remove("is-selected");
    });
    $$(".card-select input", elements.gallery).forEach((checkbox) => {
      checkbox.checked = false;
    });
  }
  renderBatchBar();
}

function selectAllVisible(checked) {
  state.selectedKeys.clear();
  if (checked) {
    for (const item of state.items) {
      if (item.key) state.selectedKeys.add(item.key);
    }
  }
  const itemsById = new Map(state.items.map((item) => [item.id, item]));
  $$(".image-card", elements.gallery).forEach((card) => {
    const item = itemsById.get(card.dataset.id);
    const selected = Boolean(item?.key && state.selectedKeys.has(item.key));
    card.classList.toggle("is-selected", selected);
    const checkbox = card.querySelector(".card-select input");
    if (checkbox) checkbox.checked = selected;
  });
  renderBatchBar();
}

function createImageCard(item) {
  const { card, media } = cardBase(item);
  const selection = document.createElement("label");
  selection.className = "card-select";
  selection.title = `选择 ${item.name}`;
  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.checked = state.selectedKeys.has(item.key);
  checkbox.setAttribute("aria-label", `选择 ${item.name}`);
  const selectionMark = document.createElement("span");
  selectionMark.setAttribute("aria-hidden", "true");
  selection.append(checkbox, selectionMark);
  selection.addEventListener("click", (event) => event.stopPropagation());
  checkbox.addEventListener("change", () => setItemSelected(item, checkbox.checked));
  card.classList.toggle("is-selected", checkbox.checked);
  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "card-delete";
  remove.textContent = "删除";
  remove.setAttribute("aria-label", `删除 ${item.name}`);
  remove.addEventListener("click", async (event) => {
    event.stopPropagation();
    await deleteImage(item);
  });
  const favorite = document.createElement("button");
  favorite.type = "button";
  favorite.className = `card-favorite${item.favorite ? " is-favorite" : ""}`;
  favorite.textContent = item.favorite ? "♥" : "♡";
  favorite.setAttribute("aria-label", item.favorite ? "取消收藏" : "收藏图片");
  favorite.addEventListener("click", async (event) => {
    event.stopPropagation();
    await toggleFavorite(item);
  });
  media.append(selection, remove, favorite);

  const body = document.createElement("div");
  body.className = "card-body";
  const name = document.createElement("h3");
  name.className = "card-name";
  name.textContent = item.stem;
  name.title = item.name;
  const meta = document.createElement("div");
  meta.className = "card-meta";
  const category = document.createElement("span");
  category.textContent = item.folderPath || "根目录";
  category.title = folderDisplay(item);
  const right = document.createElement("span");
  if (item.hasPrompt) {
    right.className = "prompt-indicator";
    right.textContent = "有提示词";
  } else {
    right.textContent = formatDate(item.modifiedAt);
  }
  meta.append(category, right);
  const tags = document.createElement("div");
  tags.className = "card-tags";
  renderCardTags(tags, [...new Set([...(item.tags || []), ...(item.autoTags || [])])]);
  body.append(name, tags, meta);
  card.append(body);

  card.addEventListener("click", () => openPreview(item));
  card.addEventListener("keydown", (event) => {
    if (event.target !== card) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openPreview(item);
    }
  });
  return card;
}

function createTrashCard(item) {
  const card = document.createElement("article");
  card.className = "image-card trash-card";
  card.dataset.id = item.id;
  const media = document.createElement("div");
  media.className = "card-media";
  const image = document.createElement("img");
  image.loading = "lazy";
  image.decoding = "async";
  image.alt = item.name;
  image.src = trashThumbUrl(item);
  image.addEventListener("load", () => image.classList.add("is-loaded"), { once: true });
  media.append(image);

  const body = document.createElement("div");
  body.className = "card-body";
  const name = document.createElement("h3");
  name.className = "card-name";
  name.textContent = item.name.replace(/\.[^.]+$/, "");
  name.title = item.name;
  const meta = document.createElement("div");
  meta.className = "card-meta";
  const category = document.createElement("span");
  category.textContent = item.category;
  const date = document.createElement("span");
  date.textContent = formatDate(item.deletedAt);
  meta.append(category, date);

  const actions = document.createElement("div");
  actions.className = "trash-actions";
  const restore = document.createElement("button");
  restore.type = "button";
  restore.className = "restore-button";
  restore.textContent = "恢复";
  restore.addEventListener("click", () => restoreTrashItem(item));
  const purge = document.createElement("button");
  purge.type = "button";
  purge.className = "purge-button";
  purge.textContent = "永久删除";
  purge.addEventListener("click", () => purgeTrashItem(item));
  actions.append(restore, purge);
  body.append(name, meta, actions);
  card.append(media, body);
  return card;
}

function renderPage(items, reset) {
  if (reset) elements.gallery.replaceChildren();
  const fragment = document.createDocumentFragment();
  const existingHeadings = $$(".timeline-heading", elements.gallery);
  let previousMonth = existingHeadings.at(-1)?.dataset.month || "";
  for (const item of items) {
    if (state.timelineMode && state.view !== "trash") {
      const month = item.timelineMonth || "unknown";
      if (month !== previousMonth) {
        const heading = document.createElement("div");
        heading.className = "timeline-heading";
        heading.dataset.month = month;
        heading.innerHTML = `<strong></strong><span></span>`;
        heading.querySelector("strong").textContent = month === "unknown"
          ? "时间未知"
          : facetValueLabel("time", month);
        heading.querySelector("span").textContent = "按图片创建或修改时间排列";
        fragment.append(heading);
        previousMonth = month;
      }
    }
    fragment.append(state.view === "trash" ? createTrashCard(item) : createImageCard(item));
  }
  elements.gallery.append(fragment);
  elements.gallery.hidden = false;
  renderBatchBar();
}

async function loadImages(reset = false) {
  if (state.view === "trash") {
    await loadTrash(reset);
    return;
  }
  if ((state.loading && !reset) || (!reset && state.exhausted)) return;
  const requestId = ++state.requestId;
  if (reset) {
    state.selectedKeys.clear();
    state.offset = 0;
    state.exhausted = false;
    state.items = [];
    renderBatchBar();
    elements.empty.hidden = true;
    elements.error.hidden = true;
  }
  setLoading(true, reset);
  renderActiveFilters();
  updateViewHeading();
  const params = new URLSearchParams({
    offset: String(reset ? 0 : state.offset),
    limit: String(state.limit),
    q: state.query,
    category: state.category,
    rootId: state.folderRootId,
    folder: state.folderPath,
    favorite: state.view === "favorites" ? "1" : "0",
    hasPrompt: state.promptOnly ? "1" : "0",
    sort: state.sort,
  });
  for (const [identifier, value] of state.facetFilters) {
    params.append("facet", `${identifier}:${value}`);
  }
  try {
    const payload = await api(`/api/images?${params.toString()}`);
    if (requestId !== state.requestId) return;
    if (payload.scanError && !payload.scannedAt) {
      throw new Error(`扫描图库失败：${payload.scanError}`);
    }
    if (payload.scanning && !payload.scannedAt) {
      updateGlobalStats(payload);
      elements.resultSummary.textContent = "网页已启动，正在后台扫描图片…";
      window.clearTimeout(state.scanPollTimer);
      state.scanPollTimer = window.setTimeout(() => loadImages(true), 750);
      return;
    }
    state.total = payload.total;
    state.offset = (reset ? 0 : state.offset) + payload.items.length;
    state.exhausted = state.offset >= payload.total || payload.items.length === 0;
    state.items = reset ? payload.items : [...state.items, ...payload.items];
    updateGlobalStats(payload);
    renderPage(payload.items, reset);
    updateResultSummary();
  } catch (error) {
    if (requestId !== state.requestId) return;
    elements.gallery.replaceChildren();
    elements.gallery.hidden = true;
    elements.error.hidden = false;
    elements.errorText.textContent = error.message;
  } finally {
    if (requestId === state.requestId) {
      setLoading(state.scanning);
      if (!state.scanning) showEmptyIfNeeded();
      updateViewHeading();
    }
  }
}

async function loadTrash(reset = true) {
  if ((state.loading && !reset) || (!reset && state.exhausted)) return;
  const requestId = ++state.requestId;
  if (reset) {
    state.offset = 0;
    state.exhausted = false;
    state.items = [];
  }
  state.selectedKeys.clear();
  renderBatchBar();
  setLoading(true, reset);
  elements.empty.hidden = true;
  elements.error.hidden = true;
  try {
    const params = new URLSearchParams({
      offset: String(reset ? 0 : state.offset),
      limit: String(state.limit),
    });
    const payload = await api(`/api/trash?${params.toString()}`);
    if (requestId !== state.requestId || state.view !== "trash") return;
    state.total = payload.total;
    state.offset = (reset ? 0 : state.offset) + payload.items.length;
    state.exhausted = state.offset >= payload.total || payload.items.length === 0;
    state.items = reset ? payload.items : [...state.items, ...payload.items];
    state.trashCount = payload.total;
    elements.trashCount.textContent = state.trashCount.toLocaleString("zh-CN");
    renderPage(payload.items, reset);
    updateResultSummary();
  } catch (error) {
    if (requestId !== state.requestId) return;
    elements.gallery.replaceChildren();
    elements.gallery.hidden = true;
    elements.error.hidden = false;
    elements.errorText.textContent = error.message;
  } finally {
    if (requestId === state.requestId) {
      setLoading(false);
      showEmptyIfNeeded();
      updateViewHeading();
    }
  }
}

function switchView(view) {
  if (!view || state.view === view) return;
  state.view = view;
  if (view === "trash") {
    state.category = "";
    state.folderRootId = "";
    state.folderPath = "";
    state.folderLabel = "";
    state.promptOnly = false;
    elements.promptFilter.setAttribute("aria-pressed", "false");
  }
  state.items = [];
  state.offset = 0;
  state.exhausted = false;
  renderActiveFilters();
  updateViewHeading();
  loadImages(true);
}

async function toggleFavorite(item) {
  try {
    const payload = await api("/api/favorite", {
      method: "POST",
      body: JSON.stringify({ key: item.key, favorite: !item.favorite }),
    });
    const wasFavorite = item.favorite;
    item.favorite = payload.favorite;
    const storedItem = state.items.find((candidate) => candidate.key === item.key);
    if (storedItem) storedItem.favorite = item.favorite;
    state.favoriteCount += payload.favorite ? 1 : wasFavorite ? -1 : 0;
    elements.favoriteCount.textContent = Math.max(0, state.favoriteCount).toLocaleString("zh-CN");
    const card = elements.gallery.querySelector(`[data-id="${item.id}"]`);
    const button = card?.querySelector(".card-favorite");
    if (button) {
      button.textContent = item.favorite ? "♥" : "♡";
      button.classList.toggle("is-favorite", item.favorite);
      button.setAttribute("aria-label", item.favorite ? "取消收藏" : "收藏图片");
    }
    if (state.previewItem?.key === item.key) {
      state.previewItem.favorite = item.favorite;
      renderPreviewFavorite();
    }
    if (state.view === "favorites" && !item.favorite && !elements.preview.open) {
      state.items = state.items.filter((candidate) => candidate.key !== item.key);
      state.selectedKeys.delete(item.key);
      card?.remove();
      state.total = Math.max(0, state.total - 1);
      renderBatchBar();
      updateResultSummary();
      showEmptyIfNeeded();
    }
    toast(item.favorite ? "已加入收藏" : "已取消收藏");
  } catch (error) {
    toast(error.message, true);
  }
}

function renderPreviewFavorite() {
  const favorite = Boolean(state.previewItem?.favorite);
  elements.detailFavorite.textContent = favorite ? "♥" : "♡";
  elements.detailFavorite.classList.toggle("is-favorite", favorite);
  elements.detailFavorite.setAttribute("aria-label", favorite ? "取消收藏" : "收藏图片");
}

function renderDetailTags(item = state.previewItem) {
  const tags = item?.tags || [];
  elements.detailTags.replaceChildren();
  if (!tags.length) {
    const empty = document.createElement("p");
    empty.className = "tag-empty";
    empty.textContent = "还没有自定义标签。";
    elements.detailTags.append(empty);
  } else {
    for (const tag of tags) {
      const chip = document.createElement("span");
      chip.className = "detail-tag";
      chip.textContent = tag;
      elements.detailTags.append(chip);
    }
  }
  elements.editTags.textContent = tags.length ? "修改标签" : "添加标签";
}

function renderAutoDimensions(item = state.previewItem) {
  elements.detailAutoTags.replaceChildren();
  const dimensions = item?.dimensions || {};
  const entries = Object.entries(dimensions).filter(([, values]) => values?.length);
  if (!entries.length) {
    const empty = document.createElement("p");
    empty.className = "tag-empty";
    empty.textContent = "暂未识别出明确维度。";
    elements.detailAutoTags.append(empty);
    return;
  }
  for (const [identifier, values] of entries) {
    const facet = state.facets.find((item) => item.id === identifier);
    const row = document.createElement("div");
    row.className = "auto-dimension-row";
    const label = document.createElement("strong");
    label.textContent = facet?.label || identifier;
    const chips = document.createElement("div");
    for (const value of values) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.textContent = facetValueLabel(identifier, value);
      chip.addEventListener("click", () => {
        state.facetFilters.set(identifier, value);
        renderFacetControls();
        renderActiveFilters();
        elements.preview.close();
        if (state.view === "trash") switchView("all");
        else loadImages(true);
      });
      chips.append(chip);
    }
    row.append(label, chips);
    elements.detailAutoTags.append(row);
  }
}

function showTagEditor() {
  if (!state.previewItem) return;
  elements.tagInput.value = (state.previewItem.tags || []).join("，");
  elements.detailTags.hidden = true;
  elements.editTags.hidden = true;
  elements.tagForm.hidden = false;
  window.setTimeout(() => {
    elements.tagInput.focus();
    elements.tagInput.select();
  }, 0);
}

function hideTagEditor() {
  elements.tagForm.hidden = true;
  elements.detailTags.hidden = false;
  elements.editTags.hidden = false;
}

function updateItemTags(item, tags) {
  item.tags = [...tags];
  const storedItem = state.items.find((candidate) => candidate.key === item.key);
  if (storedItem) storedItem.tags = [...tags];
  if (state.previewItem?.key === item.key) state.previewItem.tags = [...tags];
  const cardTags = elements.gallery.querySelector(`[data-id="${item.id}"] .card-tags`);
  if (cardTags) renderCardTags(cardTags, tags);
}

async function saveCurrentTags(event) {
  event.preventDefault();
  const item = state.previewItem;
  if (!item) return;
  const original = elements.saveTags.textContent;
  elements.saveTags.disabled = true;
  elements.saveTags.textContent = "正在保存";
  try {
    const payload = await api("/api/tags", {
      method: "POST",
      body: JSON.stringify({ key: item.key, tags: elements.tagInput.value }),
    });
    updateItemTags(item, payload.tags);
    hideTagEditor();
    renderDetailTags(state.previewItem);
    if (state.query) await loadImages(true);
    toast(payload.tags.length ? "标签已保存" : "标签已清空");
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.saveTags.disabled = false;
    elements.saveTags.textContent = original;
  }
}

function hideTagRenameForm() {
  elements.tagRenameForm.hidden = true;
  elements.tagRenameOriginal.value = "";
  elements.tagRenameValue.value = "";
}

function showTagRenameForm(tag) {
  elements.tagRenameOriginal.value = tag.name;
  elements.tagRenameValue.value = tag.name;
  elements.tagRenameHint.textContent = `当前标签：${tag.name}，用于 ${tag.count.toLocaleString("zh-CN")} 张图片`;
  elements.tagRenameForm.hidden = false;
  window.setTimeout(() => {
    elements.tagRenameValue.focus();
    elements.tagRenameValue.select();
    elements.tagRenameForm.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, 0);
}

function renderManagedTags() {
  const query = elements.tagManagerSearch.value.trim().toLocaleLowerCase("zh-CN");
  const filtered = state.managedTags.filter((tag) => tag.name.toLocaleLowerCase("zh-CN").includes(query));
  elements.tagManagerList.replaceChildren();
  elements.tagManagerCount.textContent = query
    ? `找到 ${filtered.length.toLocaleString("zh-CN")} 个`
    : `${state.managedTags.length.toLocaleString("zh-CN")} 个标签`;
  elements.tagManagerEmpty.hidden = filtered.length > 0;
  if (!filtered.length) {
    const hasSearch = Boolean(query);
    elements.tagManagerEmpty.querySelector("strong").textContent = hasSearch ? "没有匹配的标签" : "还没有标签";
    elements.tagManagerEmpty.querySelector("p").textContent = hasSearch
      ? "换一个关键词试试。"
      : "打开任意图片，在详情中添加第一个标签。";
    return;
  }
  const fragment = document.createDocumentFragment();
  for (const tag of filtered) {
    const row = document.createElement("article");
    row.className = "tag-manager-item";

    const main = document.createElement("div");
    main.className = "tag-manager-main";
    const name = document.createElement("strong");
    name.textContent = tag.name;
    const usage = document.createElement("span");
    usage.textContent = `${tag.count.toLocaleString("zh-CN")} 张图片`;
    main.append(name, usage);

    const actions = document.createElement("div");
    actions.className = "tag-manager-actions";
    const rename = document.createElement("button");
    rename.type = "button";
    rename.textContent = "重命名";
    rename.addEventListener("click", () => showTagRenameForm(tag));
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "delete-tag-button";
    remove.textContent = "删除";
    remove.addEventListener("click", () => deleteManagedTag(tag));
    actions.append(rename, remove);
    row.append(main, actions);
    fragment.append(row);
  }
  elements.tagManagerList.append(fragment);
}

async function loadManagedTags() {
  elements.tagManagerList.setAttribute("aria-busy", "true");
  try {
    const payload = await api("/api/tags");
    state.managedTags = payload.items || [];
    elements.tagManagerSummary.textContent = `${payload.total.toLocaleString("zh-CN")} 个标签，${payload.taggedImages.toLocaleString("zh-CN")} 张图片已标记`;
    renderManagedTags();
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.tagManagerList.setAttribute("aria-busy", "false");
  }
}

async function openTagManager() {
  elements.tagManagerSearch.value = "";
  hideTagRenameForm();
  if (!elements.tagManagerDialog.open) elements.tagManagerDialog.showModal();
  await loadManagedTags();
}

async function renameManagedTag(event) {
  event.preventDefault();
  const oldTag = elements.tagRenameOriginal.value;
  const newTag = elements.tagRenameValue.value.trim();
  if (!oldTag || !newTag) return;
  const original = elements.saveTagRename.textContent;
  elements.saveTagRename.disabled = true;
  elements.saveTagRename.textContent = "正在保存";
  try {
    const payload = await api("/api/tags/rename", {
      method: "POST",
      body: JSON.stringify({ oldTag, newTag }),
    });
    hideTagRenameForm();
    elements.tagManagerSearch.value = "";
    await Promise.all([loadManagedTags(), loadImages(true)]);
    toast(`已更新 ${payload.changed.toLocaleString("zh-CN")} 张图片`);
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.saveTagRename.disabled = false;
    elements.saveTagRename.textContent = original;
  }
}

async function deleteManagedTag(tag) {
  const confirmed = await askConfirm({
    title: `删除标签“${tag.name}”？`,
    text: `这个标签将从 ${tag.count.toLocaleString("zh-CN")} 张图片中移除，图片文件不会被删除。`,
    actionLabel: "删除标签",
  });
  if (!confirmed) return;
  try {
    const payload = await api("/api/tags/delete", {
      method: "POST",
      body: JSON.stringify({ tag: tag.name }),
    });
    hideTagRenameForm();
    elements.tagManagerSearch.value = "";
    await Promise.all([loadManagedTags(), loadImages(true)]);
    toast(`已从 ${payload.changed.toLocaleString("zh-CN")} 张图片移除标签`);
  } catch (error) {
    toast(error.message, true);
  }
}

function resetZoom() {
  state.zoom = 1;
  state.panX = 0;
  state.panY = 0;
  applyZoom();
}

function fitPreviewImage() {
  const naturalWidth = elements.previewImage.naturalWidth;
  const naturalHeight = elements.previewImage.naturalHeight;
  if (!naturalWidth || !naturalHeight) return;
  const areaStyle = window.getComputedStyle(panArea);
  const horizontalPadding = parseFloat(areaStyle.paddingLeft) + parseFloat(areaStyle.paddingRight);
  const verticalPadding = parseFloat(areaStyle.paddingTop) + parseFloat(areaStyle.paddingBottom);
  const availableWidth = Math.max(1, panArea.clientWidth - horizontalPadding);
  const availableHeight = Math.max(1, panArea.clientHeight - verticalPadding);
  const fitScale = Math.min(availableWidth / naturalWidth, availableHeight / naturalHeight);
  elements.previewImage.style.width = `${Math.max(1, naturalWidth * fitScale)}px`;
  elements.previewImage.style.height = `${Math.max(1, naturalHeight * fitScale)}px`;
}

function applyZoom() {
  elements.previewImage.style.transform = `translate(${state.panX}px, ${state.panY}px) scale(${state.zoom})`;
  elements.zoomLabel.textContent = state.zoom === 1 ? "适应" : `${Math.round(state.zoom * 100)}%`;
}

function changeZoom(nextZoom) {
  state.zoom = Math.min(6, Math.max(0.55, nextZoom));
  if (state.zoom <= 1) {
    state.panX = 0;
    state.panY = 0;
  }
  applyZoom();
}

async function openPreview(item) {
  state.previewItem = item;
  resetZoom();
  hideTagEditor();
  elements.previewLoading.hidden = false;
  elements.previewLoading.textContent = "正在读取原图";
  elements.previewImage.style.opacity = "0";
  elements.previewImage.style.width = "";
  elements.previewImage.style.height = "";
  elements.previewImage.removeAttribute("src");
  elements.detailName.textContent = item.stem;
  elements.detailCategory.textContent = folderDisplay(item);
  elements.detailSize.textContent = item.sizeLabel;
  elements.detailDate.textContent = formatDate(item.modifiedAt, true);
  elements.detailDimensions.textContent = item.width && item.height ? `${item.width} × ${item.height}` : "读取中";
  elements.detailPrompt.textContent = "正在读取提示词";
  elements.detailPath.textContent = `${item.rootLabel}: ${item.path}`;
  renderPreviewFavorite();
  renderDetailTags(item);
  renderAutoDimensions(item);
  renderPreviewNavigation();
  if (!elements.preview.open) elements.preview.showModal();

  try {
    const payload = await api(urlFor("/api/image", { key: item.key }));
    if (state.previewItem?.key !== item.key) return;
    state.previewItem = payload.item;
    const detail = payload.item;
    elements.detailName.textContent = detail.stem;
    elements.detailCategory.textContent = folderDisplay(detail);
    elements.detailSize.textContent = detail.sizeLabel;
    elements.detailDate.textContent = formatDate(detail.modifiedAt, true);
    elements.detailDimensions.textContent = detail.width && detail.height ? `${detail.width} × ${detail.height}` : "读取中";
    elements.detailPrompt.textContent = detail.prompt || "这张图片没有找到提示词侧车记录。";
    elements.copyPrompt.disabled = !detail.prompt;
    elements.detailPath.textContent = detail.absolutePath || `${detail.rootLabel}: ${detail.path}`;
    renderPreviewFavorite();
    renderDetailTags(detail);
    renderAutoDimensions(detail);
    elements.previewImage.alt = detail.stem;
    elements.previewImage.src = mediaUrl(detail);
  } catch (error) {
    elements.previewLoading.textContent = "原图读取失败";
    elements.detailPrompt.textContent = error.message;
  }
}

function renderPreviewNavigation() {
  const index = state.items.findIndex((item) => item.key === state.previewItem?.key);
  elements.previous.disabled = index <= 0;
  elements.next.disabled = index < 0 || (index >= state.items.length - 1 && state.exhausted);
}

async function movePreview(delta) {
  if (!state.previewItem) return;
  let index = state.items.findIndex((item) => item.key === state.previewItem.key);
  if (delta > 0 && index === state.items.length - 1 && !state.exhausted) {
    await loadImages(false);
    index = state.items.findIndex((item) => item.key === state.previewItem.key);
  }
  const next = state.items[index + delta];
  if (next) openPreview(next);
}

function askConfirm({ title, text, actionLabel = "确认" }) {
  elements.confirmTitle.textContent = title;
  elements.confirmText.textContent = text;
  elements.confirmAction.textContent = actionLabel;
  elements.confirm.showModal();
  return new Promise((resolve) => {
    elements.confirm.addEventListener(
      "close",
      () => resolve(elements.confirm.returnValue === "confirm"),
      { once: true },
    );
  });
}

async function deleteImage(item) {
  if (!item) return;
  const confirmed = await askConfirm({
    title: "移到回收站？",
    text: `“${item.name}”会移到图库回收站，可以随时恢复。`,
    actionLabel: "移到回收站",
  });
  if (!confirmed) return;
  try {
    await api("/api/delete", {
      method: "POST",
      body: JSON.stringify({ key: item.key }),
    });
    if (state.previewItem?.key === item.key) {
      if (elements.preview.open) elements.preview.close();
      state.previewItem = null;
    }
    state.trashCount += 1;
    elements.trashCount.textContent = state.trashCount.toLocaleString("zh-CN");
    toast("图片已移到回收站");
    await loadImages(true);
  } catch (error) {
    toast(error.message, true);
  }
}

function keyChunks(keys) {
  const chunks = [];
  for (let index = 0; index < keys.length; index += 1000) {
    chunks.push(keys.slice(index, index + 1000));
  }
  return chunks;
}

function selectedKeyChunks() {
  return keyChunks([...state.selectedKeys]);
}

function setCharacterAssignStatus(kind, title = "", text = "") {
  elements.characterAssignStatus.hidden = !kind;
  elements.characterAssignStatus.className = `batch-export-status${kind ? ` is-${kind}` : ""}`;
  elements.characterAssignStatusTitle.textContent = title;
  elements.characterAssignStatusText.textContent = text;
}

async function openCharacterAssignDialog(keys, label = "") {
  const uniqueKeys = [...new Set((keys || []).filter(Boolean))];
  if (!uniqueKeys.length) return;
  try {
    const library = await loadCharacterLibrary();
    if (!library.configured || !library.exists) {
      state.pendingCharacterAssignment = { keys: uniqueKeys, label };
      toast("请先配置可用的角色库根目录");
      await openCharacterLibrarySettings(true);
      return;
    }
  } catch (error) {
    toast(error.message, true);
    return;
  }

  state.characterAssignKeys = uniqueKeys;
  const count = uniqueKeys.length;
  elements.characterAssignTitle.textContent = count === 1 ? "设为角色" : "批量添加到角色库";
  elements.characterAssignSummary.textContent = count === 1
    ? `将“${label || "所选图片"}”复制到指定角色目录。`
    : `将已选的 ${count.toLocaleString("zh-CN")} 张图片复制到同一个角色目录。`;
  elements.characterNameInput.value = "";
  elements.characterNameInput.disabled = false;
  elements.runCharacterAssign.disabled = false;
  elements.runCharacterAssign.textContent = "添加到角色库";
  elements.cancelCharacterAssign.disabled = false;
  elements.cancelCharacterAssign.textContent = "取消";
  setCharacterAssignStatus("");
  if (!elements.characterAssignDialog.open) elements.characterAssignDialog.showModal();
  window.setTimeout(() => elements.characterNameInput.focus(), 0);
}

async function assignCurrentImageToCharacter() {
  if (!state.previewItem?.key) return;
  await openCharacterAssignDialog([state.previewItem.key], state.previewItem.name);
}

async function assignSelectedToCharacter() {
  if (!state.selectedKeys.size) return;
  await openCharacterAssignDialog([...state.selectedKeys]);
}

async function runCharacterAssignment(event) {
  event.preventDefault();
  const character = elements.characterNameInput.value.trim();
  const keys = [...state.characterAssignKeys];
  if (!character || !keys.length) return;

  const original = elements.runCharacterAssign.textContent;
  elements.runCharacterAssign.disabled = true;
  elements.cancelCharacterAssign.disabled = true;
  elements.characterNameInput.disabled = true;
  elements.runCharacterAssign.textContent = "正在复制";
  setCharacterAssignStatus(
    "working",
    "正在添加到角色库",
    `正在处理 ${keys.length.toLocaleString("zh-CN")} 张图片，请稍候。`,
  );

  let copied = 0;
  let copiedSidecars = 0;
  let alreadyPresent = 0;
  let failed = 0;
  let missing = 0;
  let destination = "";
  let createdCharacter = false;
  try {
    await new Promise((resolve) => window.requestAnimationFrame(() => resolve()));
    for (const chunk of keyChunks(keys)) {
      const payload = await api("/api/characters/assign", {
        method: "POST",
        body: JSON.stringify({ keys: chunk, character }),
      });
      copied += payload.copied;
      copiedSidecars += payload.copiedSidecars;
      alreadyPresent += payload.alreadyPresent;
      failed += payload.failed;
      missing += payload.missing;
      destination = payload.destination;
      createdCharacter ||= payload.createdCharacter;
    }
    await loadCharacterLibrary();
    const skipped = failed + missing;
    const details = [
      `已复制 ${copied.toLocaleString("zh-CN")} 张图片`,
      copiedSidecars ? `${copiedSidecars.toLocaleString("zh-CN")} 个提示词侧车文件` : "",
      alreadyPresent ? `${alreadyPresent.toLocaleString("zh-CN")} 张已在目标目录` : "",
      skipped ? `${skipped.toLocaleString("zh-CN")} 张未成功` : "",
      destination,
    ].filter(Boolean);
    setCharacterAssignStatus(
      "success",
      createdCharacter ? `已创建角色“${character}”并完成复制` : `已添加到角色“${character}”`,
      details.join("\n"),
    );
    if (keys.length > 1) clearSelection();
    elements.cancelCharacterAssign.textContent = "关闭";
    elements.runCharacterAssign.textContent = "再次添加";
    toast(`已将 ${copied.toLocaleString("zh-CN")} 张图片添加到角色库`, skipped > 0);
  } catch (error) {
    setCharacterAssignStatus("error", "添加角色失败", error.message || "未知错误");
    elements.runCharacterAssign.textContent = original;
    toast(error.message, true);
  } finally {
    elements.runCharacterAssign.disabled = false;
    elements.cancelCharacterAssign.disabled = false;
    elements.characterNameInput.disabled = false;
  }
}


function setBatchExportStatus(kind, title = "", text = "") {
  elements.batchExportStatus.hidden = !kind;
  elements.batchExportStatus.className = `batch-export-status${kind ? ` is-${kind}` : ""}`;
  elements.batchExportStatusTitle.textContent = title;
  elements.batchExportStatusText.textContent = text;
}


function openBatchExportDialog(mode) {
  const count = state.selectedKeys.size;
  if (!count) return;
  if (mode === "zip" && count > 1000) {
    toast("单个 ZIP 最多打包 1000 张图片，请减少选择数量", true);
    return;
  }
  state.batchExportMode = mode;
  const isZip = mode === "zip";
  elements.batchExportTitle.textContent = isZip ? "打包所选图片" : "批量保存图片";
  elements.batchExportSummary.textContent = isZip
    ? `把已选的 ${count.toLocaleString("zh-CN")} 张图片打包成一个 ZIP，保存到目标目录。`
    : `把已选的 ${count.toLocaleString("zh-CN")} 张图片复制到目标目录。`;
  elements.runBatchExport.textContent = isZip ? "开始打包" : "开始保存";
  elements.cancelBatchExport.textContent = "取消";
  setBatchExportStatus("");
  elements.batchExportPath.value = localStorage.getItem("codex-gallery-export-path") || "";
  elements.batchExportDialog.showModal();
  window.setTimeout(() => elements.batchExportPath.focus(), 0);
}

async function pickBatchExportDirectory() {
  const original = elements.pickBatchExportPath.textContent;
  elements.pickBatchExportPath.disabled = true;
  elements.pickBatchExportPath.textContent = "等待选择";
  try {
    const purpose = state.batchExportMode === "zip" ? "zip" : "save";
    const payload = await api("/api/paths/pick", {
      method: "POST",
      body: JSON.stringify({ purpose }),
    });
    if (!payload.cancelled && payload.path) elements.batchExportPath.value = payload.path;
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.pickBatchExportPath.disabled = false;
    elements.pickBatchExportPath.textContent = original;
  }
}

async function runBatchExport(event) {
  event.preventDefault();
  const destination = elements.batchExportPath.value.trim();
  if (!destination || !state.selectedKeys.size) return;
  const isZip = state.batchExportMode === "zip";
  if (isZip && state.selectedKeys.size > 1000) {
    toast("单个 ZIP 最多打包 1000 张图片，请减少选择数量", true);
    return;
  }
  const original = elements.runBatchExport.textContent;
  elements.runBatchExport.disabled = true;
  elements.cancelBatchExport.disabled = true;
  elements.batchExportPath.disabled = true;
  elements.pickBatchExportPath.disabled = true;
  elements.runBatchExport.textContent = isZip ? "正在打包" : "正在保存";
  setBatchExportStatus(
    "working",
    isZip ? "正在创建 ZIP 文件" : "正在复制图片",
    isZip
      ? `正在把 ${state.selectedKeys.size.toLocaleString("zh-CN")} 张图片写入压缩包，大图较多时请稍候。`
      : `正在把 ${state.selectedKeys.size.toLocaleString("zh-CN")} 张图片复制到目标目录。`,
  );
  let succeeded = false;
  try {
    await new Promise((resolve) => window.requestAnimationFrame(() => resolve()));
    localStorage.setItem("codex-gallery-export-path", destination);
    if (isZip) {
      const payload = await api("/api/export/zip", {
        method: "POST",
        body: JSON.stringify({ keys: [...state.selectedKeys], destination }),
      });
      const skipped = payload.failed + payload.missing;
      setBatchExportStatus(
        "success",
        skipped ? `打包完成，${skipped.toLocaleString("zh-CN")} 张未包含` : "ZIP 打包完成",
        `${payload.archivePath}\n共 ${payload.packaged.toLocaleString("zh-CN")} 张图片，${payload.archiveSizeLabel}`,
      );
      succeeded = true;
      return;
    }

    let copied = 0;
    let failed = 0;
    let missing = 0;
    for (const keys of selectedKeyChunks()) {
      const payload = await api("/api/export/copy", {
        method: "POST",
        body: JSON.stringify({ keys, destination }),
      });
      copied += payload.copied;
      failed += payload.failed;
      missing += payload.missing;
    }
    const skipped = failed + missing;
    setBatchExportStatus(
      "success",
      skipped ? `保存完成，${skipped.toLocaleString("zh-CN")} 张未成功` : "批量保存完成",
      `${destination}\n已保存 ${copied.toLocaleString("zh-CN")} 张图片`,
    );
    succeeded = true;
  } catch (error) {
    setBatchExportStatus(
      "error",
      isZip ? "ZIP 打包失败" : "批量保存失败",
      error.message || "未知错误",
    );
    toast(error.message, true);
  } finally {
    elements.runBatchExport.disabled = false;
    elements.cancelBatchExport.disabled = false;
    elements.batchExportPath.disabled = false;
    elements.pickBatchExportPath.disabled = false;
    elements.cancelBatchExport.textContent = succeeded ? "关闭" : "取消";
    elements.runBatchExport.textContent = succeeded
      ? (isZip ? "再次打包" : "再次保存")
      : original;
  }
}

function openBatchTagDialog() {
  if (!state.selectedKeys.size) return;
  elements.batchTagInput.value = "";
  elements.batchTagSummary.textContent = `为已选的 ${state.selectedKeys.size.toLocaleString("zh-CN")} 张图片添加标签，原有标签会保留。`;
  elements.batchTagDialog.showModal();
  window.setTimeout(() => elements.batchTagInput.focus(), 0);
}

async function saveBatchTags(event) {
  event.preventDefault();
  if (!state.selectedKeys.size) return;
  const tags = elements.batchTagInput.value.trim();
  if (!tags) return;
  const original = elements.saveBatchTags.textContent;
  elements.saveBatchTags.disabled = true;
  elements.saveBatchTags.textContent = "正在添加";
  let matched = 0;
  let updated = 0;
  try {
    for (const keys of selectedKeyChunks()) {
      const payload = await api("/api/tags/batch", {
        method: "POST",
        body: JSON.stringify({ keys, tags }),
      });
      matched += payload.matched;
      updated += payload.updated;
    }
    elements.batchTagDialog.close();
    clearSelection(false);
    await loadImages(true);
    const skippedSuffix = updated < matched ? "（重复标签已跳过）" : "";
    toast(`已为 ${matched.toLocaleString("zh-CN")} 张图片添加标签${skippedSuffix}`);
  } catch (error) {
    toast(error.message, true);
    if (matched) await loadImages(true);
  } finally {
    elements.saveBatchTags.disabled = false;
    elements.saveBatchTags.textContent = original;
  }
}

async function deleteSelectedImages() {
  const count = state.selectedKeys.size;
  if (!count) return;
  const confirmed = await askConfirm({
    title: `批量删除 ${count.toLocaleString("zh-CN")} 张图片？`,
    text: "所选图片会移到图库回收站，可以逐张恢复。图片对应的提示词侧车文件也会一并移动。",
    actionLabel: "批量移到回收站",
  });
  if (!confirmed) return;

  const selected = new Set(state.selectedKeys);
  const original = elements.batchDeleteButton.textContent;
  elements.batchDeleteButton.disabled = true;
  elements.batchDeleteButton.textContent = "正在删除";
  let deleted = 0;
  let failed = 0;
  try {
    for (const keys of selectedKeyChunks()) {
      const payload = await api("/api/delete/batch", {
        method: "POST",
        body: JSON.stringify({ keys }),
      });
      deleted += payload.deleted;
      failed += payload.failed;
    }
    if (state.previewItem?.key && selected.has(state.previewItem.key)) {
      if (elements.preview.open) elements.preview.close();
      state.previewItem = null;
    }
    state.trashCount += deleted;
    clearSelection(false);
    await loadImages(true);
    toast(
      failed
        ? `已移动 ${deleted.toLocaleString("zh-CN")} 张，${failed.toLocaleString("zh-CN")} 张失败`
        : `已将 ${deleted.toLocaleString("zh-CN")} 张图片移到回收站`,
      failed > 0,
    );
  } catch (error) {
    toast(error.message, true);
    if (deleted) {
      clearSelection(false);
      await loadImages(true);
    }
  } finally {
    elements.batchDeleteButton.disabled = false;
    elements.batchDeleteButton.textContent = original;
  }
}

async function deleteCurrentImage() {
  await deleteImage(state.previewItem);
}

async function restoreTrashItem(item) {
  try {
    const payload = await api("/api/trash/restore", {
      method: "POST",
      body: JSON.stringify({ id: item.id }),
    });
    toast(`已恢复到 ${payload.path}`);
    loadTrash(true);
  } catch (error) {
    toast(error.message, true);
  }
}

async function purgeTrashItem(item) {
  const confirmed = await askConfirm({
    title: "永久删除？",
    text: `“${item.name}”将无法恢复，请确认不再需要这张图片。`,
    actionLabel: "永久删除",
  });
  if (!confirmed) return;
  try {
    await api("/api/trash/delete", {
      method: "POST",
      body: JSON.stringify({ id: item.id }),
    });
    toast("图片已永久删除");
    loadTrash(true);
  } catch (error) {
    toast(error.message, true);
  }
}

async function emptyTrash() {
  const confirmed = await askConfirm({
    title: "清空回收站？",
    text: `回收站中的 ${state.trashCount} 张图片将永久删除，操作无法撤销。`,
    actionLabel: "全部永久删除",
  });
  if (!confirmed) return;
  try {
    const payload = await api("/api/trash/empty", {
      method: "POST",
      body: "{}",
    });
    toast(`已永久删除 ${payload.deleted} 张图片`);
    loadTrash(true);
  } catch (error) {
    toast(error.message, true);
  }
}

async function copyPrompt() {
  const prompt = state.previewItem?.prompt;
  if (!prompt) return;
  try {
    await navigator.clipboard.writeText(prompt);
    toast("提示词已复制");
  } catch {
    toast("复制失败，请手动选择提示词", true);
  }
}

async function revealCurrent() {
  const key = state.previewItem?.key;
  if (!key) return;
  try {
    await api("/api/reveal", {
      method: "POST",
      body: JSON.stringify({ key }),
    });
  } catch (error) {
    toast(error.message, true);
  }
}

async function deduplicateLibrary() {
  const confirmed = await askConfirm({
    title: "清理严格重复图片？",
    text: "只处理文件内容完全一致的图片，并移到可恢复的回收站。优先保留已收藏图片，其次保留有提示词和自定义标签的图片。相似但不完全相同的图片不会删除。",
    actionLabel: "开始安全清理",
  });
  if (!confirmed) return;
  const original = elements.deduplicate.textContent;
  elements.deduplicate.disabled = true;
  elements.deduplicate.textContent = "正在比对并清理";
  try {
    const payload = await api("/api/deduplicate", {
      method: "POST",
      body: JSON.stringify({ dryRun: false }),
    });
    await loadImages(true);
    toast(
      payload.removed
        ? `已将 ${payload.removed.toLocaleString("zh-CN")} 张严格重复图片移到回收站，释放候选空间 ${payload.duplicateSizeLabel}`
        : "没有发现需要清理的严格重复图片",
      payload.failed > 0,
    );
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.deduplicate.disabled = false;
    elements.deduplicate.textContent = original;
  }
}

async function cleanCodexVideoFrames() {
  const original = elements.cleanVideoFrames.textContent;
  elements.cleanVideoFrames.disabled = true;
  elements.cleanVideoFrames.textContent = "正在检查视频帧";
  try {
    const preview = await api("/api/video-frames/cleanup", {
      method: "POST",
      body: JSON.stringify({ dryRun: true }),
    });
    if (!preview.candidates) {
      toast("没有识别到 Codex 视频帧");
      return;
    }
    const confirmed = await askConfirm({
      title: `清理 ${preview.candidates.toLocaleString("zh-CN")} 张 Codex 视频帧？`,
      text: `将释放候选空间 ${preview.candidateSizeLabel}。识别到的视频帧及其提示词侧车文件会移到图库回收站，可以恢复。`,
      actionLabel: "移到回收站",
    });
    if (!confirmed) return;

    elements.cleanVideoFrames.textContent = "正在清理视频帧";
    const payload = await api("/api/video-frames/cleanup", {
      method: "POST",
      body: JSON.stringify({ dryRun: false }),
    });
    await loadImages(true);
    toast(
      payload.failed
        ? `已清理 ${payload.removed.toLocaleString("zh-CN")} 张，${payload.failed.toLocaleString("zh-CN")} 张失败`
        : `已将 ${payload.removed.toLocaleString("zh-CN")} 张 Codex 视频帧移到回收站`,
      payload.failed > 0,
    );
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.cleanVideoFrames.disabled = false;
    elements.cleanVideoFrames.textContent = original;
  }
}

function resetFilters() {
  state.query = "";
  state.category = "";
  state.folderRootId = "";
  state.folderPath = "";
  state.folderLabel = "";
  state.promptOnly = false;
  state.facetFilters.clear();
  elements.search.value = "";
  elements.promptFilter.setAttribute("aria-pressed", "false");
  renderFacetControls();
  if (state.view === "trash") switchView("all");
  else loadImages(true);
}

function applyTheme(theme) {
  if (theme === "system") document.documentElement.removeAttribute("data-theme");
  else document.documentElement.dataset.theme = theme;
  const labels = { system: "跟随系统", light: "浅色", dark: "深色" };
  elements.theme.textContent = labels[theme];
  localStorage.setItem("codex-gallery-theme", theme);
}

function cycleTheme() {
  const current = localStorage.getItem("codex-gallery-theme") || "system";
  const next = current === "system" ? "light" : current === "light" ? "dark" : "system";
  applyTheme(next);
}

let searchTimer = null;
elements.search.addEventListener("input", () => {
  window.clearTimeout(searchTimer);
  searchTimer = window.setTimeout(() => {
    state.query = elements.search.value.trim();
    if (state.view === "trash") switchView("all");
    else loadImages(true);
  }, 260);
});

elements.promptFilter.addEventListener("click", () => {
  state.promptOnly = !state.promptOnly;
  elements.promptFilter.setAttribute("aria-pressed", String(state.promptOnly));
  loadImages(true);
});

elements.timeline.addEventListener("click", () => {
  state.timelineMode = !state.timelineMode;
  elements.timeline.setAttribute("aria-pressed", String(state.timelineMode));
  if (state.timelineMode) {
    state.sort = "newest";
    elements.sort.value = "newest";
  }
  updateViewHeading();
  loadImages(true);
});

elements.sort.addEventListener("change", () => {
  state.sort = elements.sort.value;
  if (state.timelineMode && state.sort !== "newest") {
    state.timelineMode = false;
    elements.timeline.setAttribute("aria-pressed", "false");
  }
  loadImages(true);
});

elements.density.addEventListener("change", () => {
  const density = elements.density.value;
  document.body.dataset.density = density;
  localStorage.setItem("codex-gallery-density", density);
});

elements.theme.addEventListener("click", cycleTheme);
elements.deduplicate.addEventListener("click", deduplicateLibrary);
elements.cleanVideoFrames.addEventListener("click", cleanCodexVideoFrames);
elements.clearFacets.addEventListener("click", () => {
  state.facetFilters.clear();
  renderFacetControls();
  renderActiveFilters();
  loadImages(true);
});
elements.tagManagerButton.addEventListener("click", openTagManager);
elements.closeTagManager.addEventListener("click", () => elements.tagManagerDialog.close());
elements.tagManagerSearch.addEventListener("input", renderManagedTags);
elements.cancelTagRename.addEventListener("click", hideTagRenameForm);
elements.tagRenameForm.addEventListener("submit", renameManagedTag);
elements.pathSettingsButton.addEventListener("click", openPathSettings);
elements.closePathSettings.addEventListener("click", () => elements.pathSettingsDialog.close());
elements.addScanPathButton.addEventListener("click", () => showPathEditor());
elements.cancelPathEdit.addEventListener("click", hidePathEditor);
elements.scanPathForm.addEventListener("submit", savePathSettings);
elements.pickScanPath.addEventListener("click", pickScanPath);
elements.characterLibraryButton.addEventListener("click", () => openCharacterLibrarySettings());
elements.closeCharacterLibrary.addEventListener("click", () => {
  state.pendingCharacterAssignment = null;
  elements.characterLibraryDialog.close();
});
elements.characterLibraryForm.addEventListener("submit", saveCharacterLibrary);
elements.pickCharacterLibrary.addEventListener("click", pickCharacterLibrary);
elements.clearCategory.addEventListener("click", () => {
  state.category = "";
  state.folderRootId = "";
  state.folderPath = "";
  state.folderLabel = "";
  loadImages(true);
});
elements.selectAllVisible.addEventListener("change", () => {
  selectAllVisible(elements.selectAllVisible.checked);
});
elements.clearSelectionButton.addEventListener("click", () => clearSelection());
elements.batchSaveButton.addEventListener("click", () => openBatchExportDialog("copy"));
elements.batchZipButton.addEventListener("click", () => openBatchExportDialog("zip"));
elements.batchCharacterButton.addEventListener("click", assignSelectedToCharacter);
elements.batchTagButton.addEventListener("click", openBatchTagDialog);
elements.batchDeleteButton.addEventListener("click", deleteSelectedImages);
elements.cancelBatchExport.addEventListener("click", () => elements.batchExportDialog.close());
elements.pickBatchExportPath.addEventListener("click", pickBatchExportDirectory);
elements.batchExportForm.addEventListener("submit", runBatchExport);
elements.cancelBatchTag.addEventListener("click", () => elements.batchTagDialog.close());
elements.batchTagForm.addEventListener("submit", saveBatchTags);
elements.cancelCharacterAssign.addEventListener("click", () => elements.characterAssignDialog.close());
elements.characterAssignForm.addEventListener("submit", runCharacterAssignment);
elements.emptyTrash.addEventListener("click", emptyTrash);
$("#resetFiltersButton").addEventListener("click", resetFilters);
$("#retryButton").addEventListener("click", () => loadImages(true));
$$(".nav-button").forEach((button) => button.addEventListener("click", () => switchView(button.dataset.view)));

elements.rescan.addEventListener("click", async () => {
  const original = elements.rescan.textContent;
  elements.rescan.disabled = true;
  elements.rescan.textContent = "正在扫描";
  try {
    const payload = await api("/api/rescan", { method: "POST", body: "{}" });
    const warningCount = payload.scan.scanWarnings?.length || 0;
    toast(
      warningCount
        ? `扫描完成，共 ${payload.scan.total} 张图片；${warningCount} 条警告可在扫描目录设置中查看`
        : `扫描完成，共 ${payload.scan.total} 张图片`,
    );
    await loadImages(true);
  } catch (error) {
    toast(error.message, true);
  } finally {
    elements.rescan.disabled = false;
    elements.rescan.textContent = original;
  }
});

$("#closePreview").addEventListener("click", () => elements.preview.close());
elements.previous.addEventListener("click", () => movePreview(-1));
elements.next.addEventListener("click", () => movePreview(1));
elements.detailFavorite.addEventListener("click", () => state.previewItem && toggleFavorite(state.previewItem));
elements.editTags.addEventListener("click", showTagEditor);
elements.cancelTagEdit.addEventListener("click", hideTagEditor);
elements.tagForm.addEventListener("submit", saveCurrentTags);
elements.copyPrompt.addEventListener("click", copyPrompt);
elements.assignCharacter.addEventListener("click", assignCurrentImageToCharacter);
elements.reveal.addEventListener("click", revealCurrent);
elements.delete.addEventListener("click", deleteCurrentImage);
$("#zoomIn").addEventListener("click", () => changeZoom(state.zoom * 1.2));
$("#zoomOut").addEventListener("click", () => changeZoom(state.zoom / 1.2));
$("#zoomReset").addEventListener("click", resetZoom);

elements.previewImage.addEventListener("load", () => {
  if (!state.previewItem) return;
  fitPreviewImage();
  resetZoom();
  elements.previewLoading.hidden = true;
  elements.previewImage.style.opacity = "1";
  elements.detailDimensions.textContent = `${elements.previewImage.naturalWidth.toLocaleString("zh-CN")} × ${elements.previewImage.naturalHeight.toLocaleString("zh-CN")} px`;
});

elements.previewImage.addEventListener("error", () => {
  elements.previewLoading.hidden = false;
  elements.previewLoading.textContent = "原图读取失败";
});

window.addEventListener("resize", () => {
  if (!elements.preview.open || !elements.previewImage.complete) return;
  fitPreviewImage();
  resetZoom();
});

elements.previewStage.addEventListener("wheel", (event) => {
  if (!elements.preview.open) return;
  event.preventDefault();
  changeZoom(state.zoom * (event.deltaY < 0 ? 1.12 : 0.89));
}, { passive: false });

const panArea = $(".image-pan-area");
panArea.addEventListener("pointerdown", (event) => {
  if (state.zoom <= 1) return;
  state.dragging = true;
  state.dragStartX = event.clientX;
  state.dragStartY = event.clientY;
  state.panStartX = state.panX;
  state.panStartY = state.panY;
  panArea.setPointerCapture(event.pointerId);
});

panArea.addEventListener("pointermove", (event) => {
  if (!state.dragging) return;
  state.panX = state.panStartX + event.clientX - state.dragStartX;
  state.panY = state.panStartY + event.clientY - state.dragStartY;
  applyZoom();
});

function endDrag(event) {
  state.dragging = false;
  if (event.pointerId !== undefined && panArea.hasPointerCapture(event.pointerId)) {
    panArea.releasePointerCapture(event.pointerId);
  }
}

panArea.addEventListener("pointerup", endDrag);
panArea.addEventListener("pointercancel", endDrag);

elements.preview.addEventListener("click", (event) => {
  if (event.target === elements.preview) elements.preview.close();
});
elements.preview.addEventListener("close", hideTagEditor);

elements.pathSettingsDialog.addEventListener("click", (event) => {
  if (event.target === elements.pathSettingsDialog) elements.pathSettingsDialog.close();
});

elements.characterLibraryDialog.addEventListener("click", (event) => {
  if (event.target === elements.characterLibraryDialog) {
    state.pendingCharacterAssignment = null;
    elements.characterLibraryDialog.close();
  }
});

elements.characterLibraryDialog.addEventListener("cancel", () => {
  state.pendingCharacterAssignment = null;
});

elements.tagManagerDialog.addEventListener("click", (event) => {
  if (event.target === elements.tagManagerDialog) elements.tagManagerDialog.close();
});
elements.tagManagerDialog.addEventListener("close", hideTagRenameForm);

elements.batchTagDialog.addEventListener("click", (event) => {
  if (event.target === elements.batchTagDialog) elements.batchTagDialog.close();
});

elements.characterAssignDialog.addEventListener("click", (event) => {
  if (event.target === elements.characterAssignDialog && !elements.runCharacterAssign.disabled) {
    elements.characterAssignDialog.close();
  }
});

elements.characterAssignDialog.addEventListener("cancel", (event) => {
  if (elements.runCharacterAssign.disabled) event.preventDefault();
});

elements.characterAssignDialog.addEventListener("close", () => {
  state.characterAssignKeys = [];
});

elements.batchExportDialog.addEventListener("click", (event) => {
  if (event.target === elements.batchExportDialog && !elements.runBatchExport.disabled) {
    elements.batchExportDialog.close();
  }
});

elements.batchExportDialog.addEventListener("cancel", (event) => {
  if (elements.runBatchExport.disabled) event.preventDefault();
});

document.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    elements.search.focus();
    elements.search.select();
    return;
  }
  if (!elements.preview.open) return;
  if (event.key === "ArrowLeft") movePreview(-1);
  if (event.key === "ArrowRight") movePreview(1);
  if (event.key === "+" || event.key === "=") changeZoom(state.zoom * 1.2);
  if (event.key === "-") changeZoom(state.zoom / 1.2);
  if (event.key === "0") resetZoom();
});

const observer = new IntersectionObserver((entries) => {
  if (entries.some((entry) => entry.isIntersecting)) {
    loadImages(false);
  }
}, { rootMargin: "600px 0px" });
observer.observe(elements.sentinel);

async function initialize() {
  const density = localStorage.getItem("codex-gallery-density") || "standard";
  elements.density.value = density;
  document.body.dataset.density = density;
  applyTheme(localStorage.getItem("codex-gallery-theme") || "system");
  try {
    const config = await api("/api/config");
    state.paths = config.paths || [];
    renderCharacterLibrary(config.characterLibrary);
    updateDefaultPathDisplay();
    elements.pickScanPath.hidden = !config.nativeFolderPicker;
    elements.pickBatchExportPath.hidden = !config.nativeFolderPicker;
    elements.pickCharacterLibrary.hidden = !config.nativeFolderPicker;
    elements.searchShortcut.textContent = config.platform === "darwin" ? "⌘ K" : "Ctrl K";
    elements.reveal.textContent = config.platform === "darwin"
      ? "在 Finder 中显示"
      : config.platform === "win32"
        ? "在文件资源管理器中显示"
        : "在文件管理器中显示";
    if (!config.pillow) toast("未检测到 Pillow，将直接加载原图缩略", true);
  } catch {
    elements.rootPath.textContent = "无法读取图库目录";
  }
  loadImages(true);
}

initialize();

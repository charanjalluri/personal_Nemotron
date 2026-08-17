import { create } from 'zustand'

export const useAppStore = create((set, get) => ({
  // Mode: 'chat' | 'document' | 'code' | 'agent'
  mode: 'chat',
  setMode: (mode) => set({ mode }),

  // Conversations
  conversations: [],
  activeConversationId: null,
  setConversations: (convs) => set({ conversations: convs }),
  setActiveConversation: (id) => set({ activeConversationId: id }),
  addConversation: (conv) => set((s) => ({ conversations: [conv, ...s.conversations] })),
  updateConversation: (id, updates) => set((s) => ({
    conversations: s.conversations.map((c) => c.id === id ? { ...c, ...updates } : c),
  })),
  removeConversation: (id) => set((s) => ({
    conversations: s.conversations.filter((c) => c.id !== id),
    activeConversationId: s.activeConversationId === id ? null : s.activeConversationId,
  })),

  // Messages for active conversation
  messages: [],
  setMessages: (msgs) => set({ messages: msgs }),
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),
  updateLastMessage: (content) => set((s) => {
    const msgs = [...s.messages]
    if (msgs.length > 0) {
      msgs[msgs.length - 1] = { ...msgs[msgs.length - 1], content }
    }
    return { messages: msgs }
  }),
  clearMessages: () => set({ messages: [] }),

  // Streaming state
  isStreaming: false,
  streamingContent: '',
  streamingCitations: [],
  setStreaming: (val) => set({ isStreaming: val }),
  setStreamingContent: (content) => set({ streamingContent: content }),
  appendStreamingContent: (chunk) => set((s) => ({ streamingContent: s.streamingContent + chunk })),
  setStreamingCitations: (c) => set({ streamingCitations: c }),
  resetStreaming: () => set({ isStreaming: false, streamingContent: '', streamingCitations: [] }),

  // Documents
  documents: [],
  selectedDocumentIds: [],
  setDocuments: (docs) => set({ documents: docs }),
  addDocument: (doc) => set((s) => ({ documents: [doc, ...s.documents] })),
  updateDocument: (id, updates) => set((s) => ({
    documents: s.documents.map((d) => d.id === id ? { ...d, ...updates } : d),
  })),
  removeDocument: (id) => set((s) => ({
    documents: s.documents.filter((d) => d.id !== id),
    selectedDocumentIds: s.selectedDocumentIds.filter((d) => d !== id),
  })),
  toggleDocumentSelection: (id) => set((s) => ({
    selectedDocumentIds: s.selectedDocumentIds.includes(id)
      ? s.selectedDocumentIds.filter((d) => d !== id)
      : [...s.selectedDocumentIds, id],
  })),

  // Projects
  projects: [],
  activeProjectId: null,
  projectTree: null,
  setProjects: (projects) => set({ projects }),
  setActiveProject: (id) => set({ activeProjectId: id }),
  setProjectTree: (tree) => set({ projectTree: tree }),
  selectedFilePath: null,
  setSelectedFilePath: (path) => set({ selectedFilePath: path }),
  proposals: [],
  setProposals: (proposals) => set({ proposals }),

  // Settings
  settingsOpen: false,
  setSettingsOpen: (val) => set({ settingsOpen: val }),
  settings: null,
  setSettings: (s) => set({ settings: s }),

  // UI state
  sidebarOpen: true,
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
  searchQuery: '',
  setSearchQuery: (q) => set({ searchQuery: q }),

  // Error
  error: null,
  setError: (err) => set({ error: err }),
  clearError: () => set({ error: null }),
}))

import { FormEvent, useEffect, useMemo, useState } from "react";

import { askQuestion, fetchChats, fetchDocuments, type ChatListItem, type DocumentListItem, uploadPdf } from "./api";

function formatDate(value: string): string {
  return new Date(value).toLocaleString();
}

export default function App() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("Upload a PDF and ask a question to get started.");
  const [documents, setDocuments] = useState<DocumentListItem[]>([]);
  const [chats, setChats] = useState<ChatListItem[]>([]);
  const [uploadMessage, setUploadMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [isAsking, setIsAsking] = useState(false);

  const canAsk = useMemo(() => question.trim().length >= 3 && !isAsking, [question, isAsking]);

  async function loadSidebarData() {
    try {
      const [documentItems, chatItems] = await Promise.all([fetchDocuments(), fetchChats()]);
      setDocuments(documentItems);
      setChats(chatItems);
    } catch (error) {
      console.error(error);
    }
  }

  useEffect(() => {
    void loadSidebarData();
  }, []);

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedFile) {
      setErrorMessage("Please choose a PDF file first.");
      return;
    }

    setErrorMessage("");
    setUploadMessage("");
    setIsUploading(true);

    try {
      const response = await uploadPdf(selectedFile);
      setUploadMessage(`Uploaded ${response.filename} successfully.`);
      setSelectedFile(null);
      await loadSidebarData();
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Upload failed.");
    } finally {
      setIsUploading(false);
    }
  }

  async function handleAsk(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim()) {
      setErrorMessage("Please enter a question.");
      return;
    }

    setErrorMessage("");
    setIsAsking(true);

    try {
      const response = await askQuestion(question.trim());
      setAnswer(response.answer);
      setQuestion("");
      await loadSidebarData();
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Question failed.");
    } finally {
      setIsAsking(false);
    }
  }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand-card">
          <p className="eyebrow">RAG Workspace</p>
          <h1>Chat with PDF</h1>
          <p className="muted">Upload documents, retrieve relevant chunks, and answer with Groq.</p>
        </div>

        <div className="panel">
          <div className="panel-header">
            <h2>Recent Documents</h2>
          </div>
          <div className="list">
            {documents.length === 0 ? <p className="empty">No documents uploaded yet.</p> : null}
            {documents.map((document) => (
              <div key={document.id} className="list-item">
                <strong>{document.filename}</strong>
                <span>{formatDate(document.upload_time)}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">
            <h2>Recent Chats</h2>
          </div>
          <div className="list">
            {chats.length === 0 ? <p className="empty">No chat history yet.</p> : null}
            {chats.map((chat) => (
              <div key={chat.id} className="list-item">
                <strong>{chat.question}</strong>
                <span>{formatDate(chat.created_at)}</span>
              </div>
            ))}
          </div>
        </div>
      </aside>

      <main className="content">
        <section className="hero panel">
          <p className="eyebrow">Professional Demo UI</p>
          <h2>Ask grounded questions from your PDFs</h2>
          <p className="muted">This interface is wired to the FastAPI backend and works with the `/upload`, `/ask`, `/documents`, and `/chats` endpoints.</p>
        </section>

        <section className="grid">
          <form className="panel" onSubmit={handleUpload}>
            <div className="panel-header">
              <h2>Upload PDF</h2>
            </div>
            <label className="field-label" htmlFor="file-input">Select file</label>
            <input
              id="file-input"
              type="file"
              accept="application/pdf,.pdf"
              onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
            />
            <button className="primary-button" type="submit" disabled={isUploading}>
              {isUploading ? "Uploading..." : "Upload Document"}
            </button>
            {uploadMessage ? <p className="success-message">{uploadMessage}</p> : null}
          </form>

          <form className="panel" onSubmit={handleAsk}>
            <div className="panel-header">
              <h2>Ask Question</h2>
            </div>
            <label className="field-label" htmlFor="question-input">Your question</label>
            <textarea
              id="question-input"
              rows={6}
              placeholder="What is this document about?"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
            />
            <button className="primary-button" type="submit" disabled={!canAsk}>
              {isAsking ? "Thinking..." : "Ask"}
            </button>
          </form>
        </section>

        {errorMessage ? <div className="alert error">{errorMessage}</div> : null}

        <section className="panel answer-panel">
          <div className="panel-header">
            <h2>Answer</h2>
          </div>
          <div className="answer-box">{answer}</div>
        </section>
      </main>
    </div>
  );
}

import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router";
import Markdown from "../components/chat/Markdown";
import SourceList from "../components/chat/SourceList";
import MessageBubble from "../components/chat/MessageBubble";
import ChatInput from "../components/chat/ChatInput";
import { validateRegistration } from "../pages/RegisterPage";
import { formatBytes } from "../pages/DocumentsPage";
import { getErrorMessage } from "../api/client";

describe("Markdown + CodeBlock", () => {
  it("renders headings, inline code and a fenced block with language label", () => {
    render(<Markdown>{"## Title\n\nUse `len()`.\n\n```python\nprint('hi')\n```"}</Markdown>);
    expect(screen.getByRole("heading", { name: "Title" })).toBeInTheDocument();
    expect(screen.getByText("len()").tagName).toBe("CODE");
    expect(screen.getByText("python")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Copy code" })).toBeInTheDocument();
  });

  it("copies the code text to the clipboard", async () => {
    const user = userEvent.setup();
    const writeText = vi.spyOn(navigator.clipboard, "writeText").mockResolvedValue();
    render(<Markdown>{"```js\nconsole.log(1)\n```"}</Markdown>);
    await user.click(screen.getByRole("button", { name: "Copy code" }));
    expect(writeText).toHaveBeenCalledWith(expect.stringContaining("console.log(1)"));
    expect(await screen.findByRole("button", { name: "Copied" })).toBeInTheDocument();
  });

  it("does not render raw HTML from the model (XSS-safe)", () => {
    const { container } = render(<Markdown>{'<img src=x onerror="alert(1)"> hello'}</Markdown>);
    expect(container.querySelector("img")).toBeNull();
  });
});

describe("SourceList", () => {
  const sources = [
    { label: "S1", source: "os.md", scope: "kb", section: "Deadlock", page: null, score: 0.71, snippet: "Coffman", cited: true },
    { label: "S2", source: "notes.pdf", scope: "document", page: 4, score: 0.52, snippet: "pages", cited: false },
  ];

  it("summarises and expands with page references", async () => {
    const user = userEvent.setup();
    render(<SourceList sources={sources} />);
    expect(screen.getByText("2 sources")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { expanded: false }));
    expect(screen.getByText("p. 4")).toBeInTheDocument();
    expect(screen.getByText("Your document")).toBeInTheDocument();
    expect(screen.getByText("cited")).toBeInTheDocument();
    expect(screen.getByText("71% match")).toBeInTheDocument();
  });

  it("renders nothing without sources", () => {
    const { container } = render(<SourceList sources={null} />);
    expect(container).toBeEmptyDOMElement();
  });
});

describe("MessageBubble", () => {
  it("shows mode, language and latency metadata for assistant messages", () => {
    render(
      <MessageBubble
        message={{ id: 1, role: "assistant", content: "Answer", mode: "debug", language: "python", latency_ms: 1500 }}
      />
    );
    expect(screen.getByText("Answer")).toBeInTheDocument();
    expect(screen.getByText("Debug")).toBeInTheDocument();
    expect(screen.getByText("python")).toBeInTheDocument();
    expect(screen.getByText("1.5s")).toBeInTheDocument();
  });
});

describe("ChatInput", () => {
  const setup = (props = {}) => {
    const onSend = vi.fn();
    render(
      <ChatInput onSend={onSend} disabled={false} options={{ useRag: true, scope: "all", subject: "" }}
                 setOptions={vi.fn()} {...props} />
    );
    return onSend;
  };

  it("sends on Enter and trims", async () => {
    const user = userEvent.setup();
    const onSend = setup();
    await user.type(screen.getByLabelText("Message"), "  What is a closure?  {Enter}");
    expect(onSend).toHaveBeenCalledWith("What is a closure?");
  });

  it("Shift+Enter adds a newline instead of sending", async () => {
    const user = userEvent.setup();
    const onSend = setup();
    await user.type(screen.getByLabelText("Message"), "line1{Shift>}{Enter}{/Shift}line2");
    expect(onSend).not.toHaveBeenCalled();
    expect(screen.getByLabelText("Message")).toHaveValue("line1\nline2");
  });

  it("disables send for empty input and shows a pinned document", () => {
    setup({ pinnedDocument: { id: 3, name: "guide.pdf" }, onClearDocument: vi.fn() });
    expect(screen.getByRole("button", { name: "Send message" })).toBeDisabled();
    expect(screen.getByText(/Asking about: guide.pdf/)).toBeInTheDocument();
  });
});

describe("helpers", () => {
  it("validates registration like the backend", () => {
    expect(validateRegistration({ username: "ab", email: "x", password: "short", confirm: "" })).toMatchObject({
      username: expect.any(String), email: expect.any(String), password: expect.any(String),
    });
    expect(validateRegistration({ username: "alice", email: "a@b.co", password: "lettersonly", confirm: "lettersonly" }).password)
      .toMatch(/digit/);
    expect(validateRegistration({ username: "alice_1", email: "a@b.co", password: "Secret123", confirm: "Secret123" }))
      .toEqual({});
  });

  it("formats file sizes", () => {
    expect(formatBytes(500)).toBe("500 B");
    expect(formatBytes(2048)).toBe("2.0 KB");
    expect(formatBytes(5 * 1024 * 1024)).toBe("5.0 MB");
  });

  it("extracts readable API errors", () => {
    expect(getErrorMessage({ response: { data: { detail: "Conversation not found" } } })).toBe("Conversation not found");
    expect(getErrorMessage({ response: { data: { code: "VALIDATION_ERROR", errors: [{ loc: ["body", "email"], msg: "bad" }] } } }))
      .toBe("email: bad");
    expect(getErrorMessage({ message: "Network Error" })).toMatch(/Cannot reach the server/);
  });
});

describe("routing guard", () => {
  it("redirects anonymous users from protected pages to /login", async () => {
    const { AuthProvider } = await import("../context/AuthContext");
    const { default: ProtectedRoute } = await import("../components/common/ProtectedRoute");
    render(
      <MemoryRouter initialEntries={["/chat"]}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<p>login page</p>} />
            <Route element={<ProtectedRoute />}>
              <Route path="/chat" element={<p>secret chat</p>} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );
    await waitFor(() => expect(screen.getByText("login page")).toBeInTheDocument());
    expect(screen.queryByText("secret chat")).not.toBeInTheDocument();
  });
});

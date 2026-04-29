import React, { useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

type ContentBlock =
    | { type: "text"; text: string }
    | { type: "thinking"; text: string }
    | { type: "tool_use"; name: string; id: string; input: string };

type AiChatMessage = {
    role: string;
    content: string;
    blocks?: ContentBlock[];
};

type AiChatMetadata = {
    provider: string;
    model: string;
    streamed?: boolean;
    parameters?: string[];
    tokens?: string;
    stopReason?: string;
};

type AiChatViewProps = {
    content: string;
    maxLines: number;
    showMore: () => void;
};

const DIVIDER_RE = /^─+$/;

function parseAiChatContent(text: string): {
    messages: AiChatMessage[];
    metadata: AiChatMetadata;
} {
    const metadata: AiChatMetadata = {
        provider: "",
        model: "",
    };
    const messages: AiChatMessage[] = [];

    const lines = text.split("\n");
    let currentRole = "";
    let currentContent: string[] = [];
    let currentBlocks: ContentBlock[] = [];

    // Section parsing state
    let inSection = false;
    let sectionType = "";
    let sectionName = "";
    let sectionContent: string[] = [];

    function flushMessage() {
        if (!currentRole) return;
        const content = currentContent.join("\n").trim();

        // If there are structured blocks, also include any text content
        // that appeared outside of sections as a text block
        if (currentBlocks.length > 0 && content) {
            currentBlocks.push({ type: "text", text: content });
        }

        const hasStructuredBlocks = currentBlocks.length > 0;
        messages.push({
            role: currentRole,
            content: currentContent.join("\n"),
            blocks: hasStructuredBlocks ? currentBlocks : undefined,
        });
        currentRole = "";
        currentContent = [];
        currentBlocks = [];
    }

    function flushSection() {
        if (!inSection) return;
        const text = sectionContent.join("\n");

        if (sectionType === "thinking" && text) {
            currentBlocks.push({ type: "thinking", text });
        } else if (sectionType === "tool_use") {
            currentBlocks.push({
                type: "tool_use",
                name: sectionName,
                id: "",
                input: text,
            });
        } else if (text) {
            currentBlocks.push({ type: "text", text });
        }

        inSection = false;
        sectionType = "";
        sectionName = "";
        sectionContent = [];
    }

    function flushPendingText() {
        const text = currentContent.join("\n").trim();
        if (text) {
            currentBlocks.push({ type: "text", text });
            currentContent = [];
        }
    }

    for (const line of lines) {
        if (line.startsWith("Provider: ")) {
            metadata.provider = line.slice("Provider: ".length);
            continue;
        }
        if (line.startsWith("Model: ")) {
            metadata.model = line.slice("Model: ".length);
            continue;
        }
        if (line.startsWith("Tokens: ")) {
            metadata.tokens = line.slice("Tokens: ".length);
            continue;
        }
        if (line.startsWith("Parameters: ")) {
            metadata.parameters = line
                .slice("Parameters: ".length)
                .split(", ");
            continue;
        }
        if (line.startsWith("Stop Reason: ")) {
            metadata.stopReason = line.slice("Stop Reason: ".length);
            continue;
        }
        if (line === "[Streamed]") {
            metadata.streamed = true;
            continue;
        }

        // Section markers: "── Thinking ──" or "── Tool Use: Name ──"
        const thinkingMatch = line.match(
            /^─+ Thinking ─+$/,
        );
        const toolUseMatch = line.match(
            /^─+ Tool Use: (.+?) ─+$/,
        );

        if (thinkingMatch) {
            flushPendingText();
            flushSection();
            inSection = true;
            sectionType = "thinking";
            continue;
        }

        if (toolUseMatch) {
            flushPendingText();
            flushSection();
            inSection = true;
            sectionType = "tool_use";
            sectionName = toolUseMatch[1];
            continue;
        }

        // Divider — may close a section or flush a message
        if (DIVIDER_RE.test(line)) {
            if (inSection) {
                flushSection();
                continue;
            }
            // Don't flush if we're collecting structured blocks —
            // dividers between sections are just noise within a single message.
            if (currentBlocks.length === 0) {
                flushMessage();
            }
            continue;
        }

        // Role labels: "⚙ [System]", "👤 [User]", etc.
        const roleMatch = line.match(
            /^[^\s]* \[(System|User|Assistant|Tool|Function|Developer)\]$/,
        );
        if (roleMatch) {
            flushSection();
            flushMessage();
            currentRole = roleMatch[1].toLowerCase();
            continue;
        }

        // Content lines
        if (inSection) {
            sectionContent.push(line);
        } else if (currentRole) {
            currentContent.push(line);
        }
    }

    flushSection();

    // Any remaining text content that wasn't in a section
    if (currentRole) {
        const textContent = currentContent.join("\n").trim();
        if (textContent) {
            currentBlocks.push({ type: "text", text: textContent });
        }
        if (currentBlocks.length > 0) {
            messages.push({
                role: currentRole,
                content: currentContent.join("\n"),
                blocks: currentBlocks,
            });
        }
    }

    return { messages, metadata };
}

function RoleIcon({ role }: { role: string }) {
    switch (role) {
        case "system":
            return <span className="ai-chat-icon system">&#9881;</span>;
        case "user":
            return <span className="ai-chat-icon user">&#9786;</span>;
        case "assistant":
            return <span className="ai-chat-icon assistant">&#9733;</span>;
        case "tool":
            return <span className="ai-chat-icon tool">&#9830;</span>;
        default:
            return <span className="ai-chat-icon">{role[0]}</span>;
    }
}

function ThinkingBlock({
    text,
    useMarkdown,
}: {
    text: string;
    useMarkdown: boolean;
}) {
    const [expanded, setExpanded] = useState(false);

    return (
        <div className="ai-chat-thinking-block">
            <div
                className="ai-chat-thinking-header"
                onClick={() => setExpanded(!expanded)}
            >
                <span className="ai-chat-thinking-toggle">
                    {expanded ? "▼" : "▶"}
                </span>
                <span className="ai-chat-thinking-label">Thinking</span>
            </div>
            {expanded && (
                <div className="ai-chat-thinking-content">
                    {useMarkdown ? (
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                            {text}
                        </ReactMarkdown>
                    ) : (
                        <pre className="ai-chat-plain">{text}</pre>
                    )}
                </div>
            )}
        </div>
    );
}

function ToolUseBlock({ name, input }: { name: string; input: string }) {
    let parsed: string;
    let isValid = true;
    try {
        parsed = JSON.stringify(JSON.parse(input), null, 2);
    } catch {
        parsed = input;
        isValid = false;
    }

    return (
        <div className="ai-chat-tool-use-block">
            <div className="ai-chat-tool-use-header">
                <span className="ai-chat-icon tool">&#9830;</span>
                <span className="ai-chat-tool-use-name">{name}</span>
                {!isValid && (
                    <span className="ai-chat-tool-use-warning">
                        (invalid JSON)
                    </span>
                )}
            </div>
            <pre className="ai-chat-tool-use-json">{parsed}</pre>
        </div>
    );
}

function BlockRenderer({
    block,
    useMarkdown,
}: {
    block: ContentBlock;
    useMarkdown: boolean;
}) {
    switch (block.type) {
        case "thinking":
            return (
                <ThinkingBlock
                    text={block.text}
                    useMarkdown={useMarkdown}
                />
            );
        case "tool_use":
            return (
                <ToolUseBlock name={block.name} input={block.input} />
            );
        case "text":
            return useMarkdown ? (
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {block.text}
                </ReactMarkdown>
            ) : (
                <pre className="ai-chat-plain">{block.text}</pre>
            );
    }
}

function MessageBubble({
    message,
    useMarkdown,
}: {
    message: AiChatMessage;
    useMarkdown: boolean;
}) {
    const isUser = message.role === "user";
    const isSystem = message.role === "system";

    const content = message.blocks ? (
        <div className="ai-chat-message-content">
            {message.blocks.map((block, i) => (
                <BlockRenderer
                    key={i}
                    block={block}
                    useMarkdown={useMarkdown}
                />
            ))}
        </div>
    ) : (
        <div className="ai-chat-message-content">
            {useMarkdown ? (
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {message.content}
                </ReactMarkdown>
            ) : (
                <pre className="ai-chat-plain">{message.content}</pre>
            )}
        </div>
    );

    return (
        <div
            className={`ai-chat-message ${isUser ? "user" : isSystem ? "system" : "assistant"}`}
        >
            <div className="ai-chat-message-header">
                <RoleIcon role={message.role} />
                <span className="ai-chat-role">
                    {message.role.charAt(0).toUpperCase() +
                        message.role.slice(1)}
                </span>
            </div>
            {content}
        </div>
    );
}

export default function AiChatView({
    content,
    maxLines,
    showMore,
}: AiChatViewProps) {
    const [useMarkdown, setUseMarkdown] = useState(true);
    const { messages, metadata } = useMemo(
        () => parseAiChatContent(content),
        [content],
    );

    if (!content || content.length === 0) {
        return null;
    }

    const visibleMessages = messages.slice(0, maxLines);
    const hasMore = messages.length > maxLines;

    return (
        <div className="ai-chat-container">
            <div className="ai-chat-toolbar">
                <span className="ai-chat-provider-badge">
                    {metadata.provider}
                </span>
                {metadata.model && (
                    <span className="ai-chat-model-badge">
                        {metadata.model}
                    </span>
                )}
                {metadata.tokens && (
                    <span className="ai-chat-token-badge">
                        {metadata.tokens}
                    </span>
                )}
                {metadata.streamed && (
                    <span className="ai-chat-streamed-badge">
                        Streamed
                    </span>
                )}
                <label className="ai-chat-markdown-toggle">
                    <input
                        type="checkbox"
                        checked={useMarkdown}
                        onChange={(e) => setUseMarkdown(e.target.checked)}
                    />{" "}
                    Markdown
                </label>
            </div>

            {metadata.parameters && metadata.parameters.length > 0 && (
                <div className="ai-chat-params">
                    {metadata.parameters.map((p, i) => (
                        <span key={i} className="ai-chat-param-badge">
                            {p}
                        </span>
                    ))}
                </div>
            )}

            <div className="ai-chat-messages">
                {visibleMessages.map((msg, i) => (
                    <MessageBubble
                        key={i}
                        message={msg}
                        useMarkdown={useMarkdown}
                    />
                ))}
                {hasMore && (
                    <button
                        className="btn btn-xs btn-info ai-chat-show-more"
                        onClick={showMore}
                    >
                        Show more
                    </button>
                )}
            </div>
        </div>
    );
}

import React, { useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

type AiChatMessage = {
    role: string;
    content: string;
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

        // Divider — flush current message
        if (line.match(/^─+$/)) {
            if (currentRole) {
                messages.push({
                    role: currentRole,
                    content: currentContent.join("\n"),
                });
                currentRole = "";
                currentContent = [];
            }
            continue;
        }

        // Role labels: "⚙ [System]", "👤 [User]", etc.
        const roleMatch = line.match(
            /^[^\s]* \[(System|User|Assistant|Tool|Function|Developer)\]$/,
        );
        if (roleMatch) {
            if (currentRole) {
                messages.push({
                    role: currentRole,
                    content: currentContent.join("\n"),
                });
                currentContent = [];
            }
            currentRole = roleMatch[1].toLowerCase();
            continue;
        }

        if (currentRole) {
            currentContent.push(line);
        }
    }

    if (currentRole) {
        messages.push({
            role: currentRole,
            content: currentContent.join("\n"),
        });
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

function MessageBubble({
    message,
    useMarkdown,
}: {
    message: AiChatMessage;
    useMarkdown: boolean;
}) {
    const isUser = message.role === "user";
    const isSystem = message.role === "system";

    const content = useMarkdown ? (
        <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {message.content}
        </ReactMarkdown>
    ) : (
        <pre className="ai-chat-plain">{message.content}</pre>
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
            <div className="ai-chat-message-content">{content}</div>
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

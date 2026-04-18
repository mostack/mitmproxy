import React, { Suspense } from "react";

type ContentRendererProps = {
    content: string;
    maxLines: number;
    showMore: () => void;
    viewName?: string;
};

const AiChatView = React.lazy(
    () =>
        import("./AiChatView.js") as unknown as Promise<{
            default: React.ComponentType<ContentRendererProps>;
        }>,
);

const ContentRenderer = React.memo(function ContentRenderer({
    content,
    maxLines,
    showMore,
    viewName,
}: ContentRendererProps) {
    if (content.length === 0) {
        return null;
    }

    if (viewName === "AI Chat") {
        return (
            <Suspense fallback={<pre>Loading AI Chat view...</pre>}>
                <AiChatView
                    content={content}
                    maxLines={maxLines}
                    showMore={showMore}
                />
            </Suspense>
        );
    }

    return (
        <pre>
            {content.split("\n").map((line, i) =>
                i === maxLines ? (
                    <button
                        key="showmore"
                        onClick={showMore}
                        className="btn btn-xs btn-info"
                    >
                        <i
                            className="fa fa-angle-double-down"
                            aria-hidden="true"
                        />{" "}
                        Show more
                    </button>
                ) : (
                    <div key={i}>{line}</div>
                ),
            )}
        </pre>
    );
});
export default ContentRenderer;

import React, { useState } from 'react';
import { Check, Copy } from 'lucide-react';

interface AcademicMarkdownProps {
  content: string;
  className?: string;
}

function renderInlineFormatting(text: string): React.ReactNode[] {
  const parts: React.ReactNode[] = [];
  // Match inline code `...`, bold **...**, or inline math $...$
  const pattern = /(`[^`]+`|\*\*[^*]+\*\*|\$[^$\n]+\$|\*[^*\n]+\*)/g;
  let lastIdx = 0;
  let match: RegExpExecArray | null;
  let keyCounter = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIdx) {
      parts.push(text.slice(lastIdx, match.index));
    }
    const token = match[0];
    if (token.startsWith('`') && token.endsWith('`')) {
      parts.push(
        <code
          key={keyCounter++}
          className="px-1.5 py-0.5 mx-0.5 rounded bg-[var(--bg-surface)] border border-[var(--border-subtle)] font-code text-[0.85em] text-[var(--accent-primary)]"
        >
          {token.slice(1, -1)}
        </code>
      );
    } else if (token.startsWith('**') && token.endsWith('**')) {
      parts.push(
        <strong key={keyCounter++} className="font-semibold text-[var(--text-primary)]">
          {token.slice(2, -2)}
        </strong>
      );
    } else if (token.startsWith('$') && token.endsWith('$')) {
      parts.push(
        <span
          key={keyCounter++}
          className="px-1.5 py-0.5 mx-0.5 rounded bg-[var(--highlight-sage)]/50 font-code text-[0.88em] text-[var(--accent-primary)]"
        >
          {token.slice(1, -1)}
        </span>
      );
    } else if (token.startsWith('*') && token.endsWith('*')) {
      parts.push(
        <em key={keyCounter++} className="italic">
          {token.slice(1, -1)}
        </em>
      );
    }
    lastIdx = match.index + token.length;
  }
  if (lastIdx < text.length) {
    parts.push(text.slice(lastIdx));
  }
  return parts;
}

function CodeBlock({ language, code }: { language: string; code: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="my-3 rounded-xl overflow-hidden border border-[var(--border-color)] bg-[#1B221F] text-[#E6ECE7]">
      <div className="flex items-center justify-between px-3.5 py-1.5 bg-[#131816] border-b border-white/10 text-[11px] font-code uppercase tracking-wider text-neutral-400">
        <span>{language || 'code'}</span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex items-center gap-1 hover:text-white transition-colors"
        >
          {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
          <span>{copied ? 'Copied' : 'Copy'}</span>
        </button>
      </div>
      <pre className="p-3.5 text-xs leading-relaxed font-code overflow-x-auto whitespace-pre">
        <code>{code}</code>
      </pre>
    </div>
  );
}

export const AcademicMarkdown: React.FC<AcademicMarkdownProps> = ({ content, className = '' }) => {
  if (!content) return null;

  // Split by fenced code blocks or display math blocks first
  const segments: Array<{ type: 'text' | 'code' | 'math'; value: string; lang?: string }> = [];
  const blockRegex = /(```([a-zA-Z0-9_+-]*)\n[\s\S]*?```|\$\$[\s\S]*?\$\$)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = blockRegex.exec(content)) !== null) {
    if (match.index > lastIndex) {
      segments.push({ type: 'text', value: content.slice(lastIndex, match.index) });
    }
    const raw = match[0];
    if (raw.startsWith('```')) {
      const firstNewline = raw.indexOf('\n');
      const lang = raw.slice(3, firstNewline).trim();
      const body = raw.slice(firstNewline + 1, raw.length - 3).replace(/\n$/, '');
      segments.push({ type: 'code', value: body, lang });
    } else if (raw.startsWith('$$')) {
      segments.push({ type: 'math', value: raw.slice(2, -2).trim() });
    }
    lastIndex = match.index + raw.length;
  }
  if (lastIndex < content.length) {
    segments.push({ type: 'text', value: content.slice(lastIndex) });
  }

  return (
    <div className={`space-y-2.5 text-sm leading-relaxed min-w-0 max-w-full overflow-x-auto break-words text-[var(--text-primary)] ${className}`}>
      {segments.map((seg, sIdx) => {
        if (seg.type === 'code') {
          return <CodeBlock key={sIdx} language={seg.lang || 'code'} code={seg.value} />;
        }
        if (seg.type === 'math') {
          return (
            <div
              key={sIdx}
              className="my-2 px-4 py-2.5 rounded-xl bg-[var(--bg-surface)] border border-[var(--border-color)] font-code text-xs text-center text-[var(--accent-primary)] overflow-x-auto"
            >
              {seg.value}
            </div>
          );
        }

        const lines = seg.value.split('\n');
        const elements: React.ReactNode[] = [];
        let listBuffer: { ordered: boolean; items: string[] } | null = null;
        let tableBuffer: string[][] = [];

        const flushList = (keyPrefix: string) => {
          if (!listBuffer) return;
          const items = listBuffer.items;
          if (listBuffer.ordered) {
            elements.push(
              <ol key={`${keyPrefix}-ol`} className="list-decimal pl-5 space-y-1 my-1.5">
                {items.map((it, idx) => (
                  <li key={idx}>{renderInlineFormatting(it)}</li>
                ))}
              </ol>
            );
          } else {
            elements.push(
              <ul key={`${keyPrefix}-ul`} className="list-disc pl-5 space-y-1 my-1.5">
                {items.map((it, idx) => (
                  <li key={idx}>{renderInlineFormatting(it)}</li>
                ))}
              </ul>
            );
          }
          listBuffer = null;
        };

        const flushTable = (keyPrefix: string) => {
          if (!tableBuffer.length) return;
          const rows = tableBuffer.filter((r) => !r.every((cell) => /^[-:\s]+$/.test(cell)));
          if (rows.length > 0) {
            const [header, ...body] = rows;
            elements.push(
              <div key={`${keyPrefix}-tbl`} className="overflow-x-auto my-2 rounded-lg border border-[var(--border-color)]">
                <table className="w-full text-xs text-left border-collapse">
                  <thead className="bg-[var(--bg-surface)] font-semibold">
                    <tr>
                      {header.map((col, ci) => (
                        <th key={ci} className="px-3 py-2 border-b border-[var(--border-color)]">
                          {renderInlineFormatting(col)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {body.map((r, ri) => (
                      <tr key={ri} className="border-b border-[var(--border-subtle)] last:border-b-0">
                        {r.map((col, ci) => (
                          <td key={ci} className="px-3 py-1.5">
                            {renderInlineFormatting(col)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
          }
          tableBuffer = [];
        };

        lines.forEach((rawLine, lIdx) => {
          const line = rawLine.trimEnd();
          const trimmed = line.trim();

          if (trimmed.startsWith('|') && trimmed.endsWith('|')) {
            flushList(`${sIdx}-${lIdx}`);
            const cells = trimmed.slice(1, -1).split('|').map((c) => c.trim());
            tableBuffer.push(cells);
            return;
          } else {
            flushTable(`${sIdx}-${lIdx}`);
          }

          if (!trimmed) {
            flushList(`${sIdx}-${lIdx}`);
            return;
          }

          if (/^[=-]{3,}$/.test(trimmed)) {
            flushList(`${sIdx}-${lIdx}`);
            elements.push(<hr key={`${sIdx}-hr-${lIdx}`} className="border-[var(--border-color)] my-1.5" />);
            return;
          }

          const headingMatch = /^(#{1,4})\s+(.+)$/.exec(trimmed);
          if (headingMatch) {
            flushList(`${sIdx}-${lIdx}`);
            const level = headingMatch[1].length;
            const headingText = headingMatch[2];
            const cls =
              level <= 2
                ? 'font-editorial text-base font-bold text-[var(--text-primary)] pt-1.5'
                : 'text-sm font-semibold text-[var(--accent-primary)] pt-1';
            elements.push(
              <div key={`${sIdx}-h-${lIdx}`} className={cls}>
                {renderInlineFormatting(headingText)}
              </div>
            );
            return;
          }

          if (trimmed.startsWith('> ')) {
            flushList(`${sIdx}-${lIdx}`);
            elements.push(
              <blockquote
                key={`${sIdx}-bq-${lIdx}`}
                className="pl-3 border-l-2 border-[var(--accent-primary)] text-[var(--text-secondary)] italic my-1"
              >
                {renderInlineFormatting(trimmed.slice(2))}
              </blockquote>
            );
            return;
          }

          const ulMatch = /^[-*•]\s+(.+)$/.exec(trimmed);
          if (ulMatch) {
            if (listBuffer && listBuffer.ordered) flushList(`${sIdx}-${lIdx}`);
            if (!listBuffer) listBuffer = { ordered: false, items: [] };
            listBuffer.items.push(ulMatch[1]);
            return;
          }

          const olMatch = /^\d+[.)]\s+(.+)$/.exec(trimmed);
          if (olMatch) {
            if (listBuffer && !listBuffer.ordered) flushList(`${sIdx}-${lIdx}`);
            if (!listBuffer) listBuffer = { ordered: true, items: [] };
            listBuffer.items.push(olMatch[1]);
            return;
          }

          flushList(`${sIdx}-${lIdx}`);
          elements.push(
            <p key={`${sIdx}-p-${lIdx}`} className="text-[var(--text-primary)]">
              {renderInlineFormatting(trimmed)}
            </p>
          );
        });

        flushList(`${sIdx}-end`);
        flushTable(`${sIdx}-end-t`);
        return <React.Fragment key={sIdx}>{elements}</React.Fragment>;
      })}
    </div>
  );
};

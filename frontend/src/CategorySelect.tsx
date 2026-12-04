import { useEffect, useId, useRef, useState } from "react";
import { ChevronDown, Check } from "lucide-react";
import { categoryCatalogue } from "./categoryCatalogue";
import "./categorySelect.css";

const categories = Object.entries(categoryCatalogue)
  .map(([id, category]) => ({ id, ...category }))
  .sort((a, b) => a.label.localeCompare(b.label, "en"));
const all = { id: "", label: "All categories" };
function revealOption(option: Element | null | undefined) {
  if (!option?.parentElement) return;
  const list = option.parentElement;
  const row = option.getBoundingClientRect(),
    box = list.getBoundingClientRect();
  if (row.top < box.top) list.scrollTop -= box.top - row.top;
  else if (row.bottom > box.bottom) list.scrollTop += row.bottom - box.bottom;
}

export default function CategorySelect({
  value,
  disabled,
  onChange,
}: {
  value: string;
  disabled: boolean;
  onChange: (id: string) => void;
}) {
  const uid = useId();
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [active, setActive] = useState<string | null>(null);
  const matches = categories.filter((c) =>
    c.label.toLowerCase().includes(search.trim().toLowerCase()),
  );
  const options = [all, ...matches];
  const optionId = (id: string) => `${uid}-option-${id || "all"}`;
  const visible = open && !disabled;
  function close(restore = false) {
    setOpen(false);
    if (restore) trigger.current?.focus();
  }
  function choose(id: string) {
    onChange(id);
    close(true);
  }
  useEffect(() => {
    if (!visible) return;
    input.current?.focus();
    const current = root.current?.querySelector('[aria-selected="true"]');
    revealOption(current);
    const outside = (e: PointerEvent) => {
      if (!root.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", outside);
    return () => document.removeEventListener("pointerdown", outside);
  }, [visible]);
  useEffect(() => {
    if (visible && active !== null)
      revealOption(document.getElementById(`${uid}-option-${active || "all"}`));
  }, [active, visible, uid]);
  return (
    <div
      className="tx-category"
      ref={root}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) close();
      }}
      onKeyDown={(e) => {
        if (
          e.key === "Tab" &&
          visible &&
          (e.target !== input.current || e.shiftKey)
        ) {
          const button = trigger.current!;
          const candidates = Array.from(
            button.form?.querySelectorAll<HTMLElement>(
              "button, input, select, textarea, a[href]",
            ) ?? [],
          ).filter(
            (node) =>
              !root.current?.contains(node) &&
              !node.matches(":disabled") &&
              node.tabIndex >= 0,
          );
          const next = e.shiftKey
            ? candidates
                .filter(
                  (node) =>
                    !!(
                      button.compareDocumentPosition(node) &
                      Node.DOCUMENT_POSITION_PRECEDING
                    ),
                )
                .at(-1)
            : candidates.find(
                (node) =>
                  !!(
                    button.compareDocumentPosition(node) &
                    Node.DOCUMENT_POSITION_FOLLOWING
                  ),
              );
          close();
          if (next) {
            e.preventDefault();
            next.focus();
          }
        }
        if (e.key === "Escape" && visible) {
          e.preventDefault();
          e.stopPropagation();
          close(true);
        }
      }}
    >
      <span id={`${uid}-label`} className="tx-category-label">
        Category
      </span>
      <button
        type="button"
        className="tx-category-trigger"
        ref={trigger}
        disabled={disabled}
        aria-labelledby={`${uid}-label ${uid}-value`}
        aria-expanded={visible}
        aria-controls={visible ? `${uid}-panel` : undefined}
        onClick={() => {
          if (visible) close();
          else {
            setSearch("");
            setActive(null);
            setOpen(true);
          }
        }}
      >
        <span id={`${uid}-value`}>
          {value ? categoryCatalogue[value].label : all.label}
        </span>
        <ChevronDown size={16} aria-hidden="true" />
      </button>
      {visible && (
        <div className="tx-category-panel" id={`${uid}-panel`}>
          <label htmlFor={`${uid}-search`}>Search categories</label>
          <input
            id={`${uid}-search`}
            ref={input}
            type="text"
            role="combobox"
            autoComplete="off"
            aria-autocomplete="list"
            aria-expanded="true"
            aria-controls={`${uid}-list`}
            aria-activedescendant={
              active === null ? undefined : optionId(active)
            }
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setActive(null);
            }}
            onKeyDown={(e) => {
              if (e.nativeEvent.isComposing) return;
              if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                e.preventDefault();
                const index = options.findIndex((o) => o.id === active);
                const next =
                  index < 0
                    ? e.key === "ArrowDown"
                      ? 0
                      : options.length - 1
                    : Math.max(
                        0,
                        Math.min(
                          options.length - 1,
                          index + (e.key === "ArrowDown" ? 1 : -1),
                        ),
                      );
                setActive(options[next].id);
              } else if (e.key === "Enter") {
                e.preventDefault();
                if (active !== null) choose(active);
              }
            }}
          />
          <button
            type="button"
            className="tx-link tx-category-clear"
            onClick={() => {
              setSearch("");
              setActive(null);
              input.current?.focus();
            }}
          >
            Clear search
          </button>
          <div
            role="listbox"
            aria-labelledby={`${uid}-label`}
            id={`${uid}-list`}
            className="tx-category-options"
          >
            {options.map((o) => (
              <div
                key={o.id}
                id={optionId(o.id)}
                role="option"
                aria-selected={value === o.id}
                className={`tx-category-option${active === o.id ? " is-active" : ""}`}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => choose(o.id)}
              >
                <span>{o.label}</span>
                {value === o.id && <Check size={16} aria-hidden="true" />}
              </div>
            ))}
          </div>
          <p role="status" className="tx-category-count">
            {matches.length
              ? `${matches.length} categories found`
              : "No categories match your search"}
          </p>
        </div>
      )}
    </div>
  );
}

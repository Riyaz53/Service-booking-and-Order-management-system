// Form inputs with a label and an error message under them.

const fieldClass =
  "w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";

type FieldWrapperProps = { label?: string; error?: string; id: string; children: React.ReactNode };

function FieldWrapper({ label, error, id, children }: FieldWrapperProps) {
  return (
    <div className="space-y-1">
      {label && (
        <label htmlFor={id} className="block text-sm font-medium text-slate-700">
          {label}
        </label>
      )}
      {children}
      {error && <p className="text-sm text-red-600">{error}</p>}
    </div>
  );
}

type InputProps = React.InputHTMLAttributes<HTMLInputElement> & { label?: string; error?: string };

export function Input({ label, error, id, className = "", ...rest }: InputProps) {
  const inputId = id || rest.name || label || "input";
  return (
    <FieldWrapper label={label} error={error} id={inputId}>
      <input id={inputId} {...rest} className={`${fieldClass} ${error ? "border-red-500" : ""} ${className}`} />
    </FieldWrapper>
  );
}

type SelectProps = React.SelectHTMLAttributes<HTMLSelectElement> & { label?: string; error?: string };

export function Select({ label, error, id, className = "", children, ...rest }: SelectProps) {
  const selectId = id || rest.name || label || "select";
  return (
    <FieldWrapper label={label} error={error} id={selectId}>
      <select id={selectId} {...rest} className={`${fieldClass} ${className}`}>
        {children}
      </select>
    </FieldWrapper>
  );
}

type TextareaProps = React.TextareaHTMLAttributes<HTMLTextAreaElement> & { label?: string; error?: string };

export function Textarea({ label, error, id, className = "", ...rest }: TextareaProps) {
  const textareaId = id || rest.name || label || "textarea";
  return (
    <FieldWrapper label={label} error={error} id={textareaId}>
      <textarea id={textareaId} rows={3} {...rest} className={`${fieldClass} ${className}`} />
    </FieldWrapper>
  );
}

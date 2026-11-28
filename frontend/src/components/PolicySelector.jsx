const POLICIES = [
  { id: "demo", label: "Demo (relaxed)" },
  { id: "kyc", label: "KYC strict" },
  { id: "proctor", label: "Exam proctor" },
  { id: "upload", label: "Upload review" },
];

export default function PolicySelector({ value, onChange }) {
  return (
    <div className="panel p-4">
      <div className="mb-2 text-[10px] font-medium text-zinc-300">Verification policy</div>
      <div className="grid grid-cols-2 gap-1.5">
        {POLICIES.map((p) => (
          <button
            key={p.id}
            type="button"
            onClick={() => onChange(p.id)}
            className={`rounded border px-2 py-2 text-left font-mono text-[10px] ${
              value === p.id ? "border-verified/40 bg-verified/10 text-verified" : "border-white/10 text-zinc-500 hover:text-zinc-200"
            }`}
          >
            {p.label}
          </button>
        ))}
      </div>
    </div>
  );
}
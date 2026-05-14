export default function ErrorStatusBox({ error }) {
  if (!error) return null;
  return (
    <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">
      <div className="font-semibold">Action needed</div>
      <div className="mt-1">{error}</div>
    </div>
  );
}

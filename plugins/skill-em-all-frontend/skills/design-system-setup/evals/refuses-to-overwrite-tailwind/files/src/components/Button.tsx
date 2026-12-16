export function Button(props: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button {...props} className={`rounded-md bg-brand px-4 py-2 text-white ${props.className ?? ""}`} />;
}

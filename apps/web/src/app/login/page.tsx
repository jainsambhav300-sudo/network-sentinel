import { LoginForm } from "@/components/login-form";

export default async function LoginPage({ searchParams }: { searchParams: Promise<{ expired?: string }> }) {
  const params = await searchParams;
  return (
    <main className="login-screen">
      <section className="login-card">
        <div className="login-brand-mark">N</div>
        <p className="login-eyebrow">NETWORK SENTINEL</p>
        <h1>Security Operations</h1>
        <p className="login-description">Sign in with your administrator, analyst, or viewer account.</p>
        <LoginForm expired={params.expired === "1"} />
      </section>
      <p className="login-footer">LOCAL SECURITY OPERATIONS · AUTHENTICATED ACCESS</p>
    </main>
  );
}

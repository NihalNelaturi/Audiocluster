import "./globals.css";
import AppShell from "@/components/AppShell";

export const metadata = {
  title: "AudioCluster VAE Studio",
  description: "Local VAE audio clustering interface"
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}

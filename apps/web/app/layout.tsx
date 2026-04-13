import type { Metadata } from "next";
import { Noto_Sans_SC } from "next/font/google";

import { Providers } from "@/components/providers";
import "./globals.css";

const notoSans = Noto_Sans_SC({
  subsets: ["latin"],
  weight: ["400", "500", "700"],
});

export const metadata: Metadata = {
  title: "A 股行情查询",
  description: "A 股股票查询、K 线、指标与 AI 走势说明",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body className={notoSans.className}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}

import React from "react";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-8 text-center bg-slate-50">
      <div className="max-w-2xl rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 mb-4">
          <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
          Day-0 Clean Skeleton Ready
        </div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 mb-2">
          AI-Vibe-Coding Workspace
        </h1>
        <p className="text-slate-600 mb-6">
          Mã nguồn đã được dọn sạch về trạng thái Clean Architecture Day-0.
          Hãy gửi đề bài mới (Client Brief) vào Chat Canvas để bắt đầu triển khai sản phẩm!
        </p>
      </div>
    </main>
  );
}

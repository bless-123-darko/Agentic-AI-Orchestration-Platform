"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { authApi, projectsApi } from "@/lib/api";
import { useAuthStore } from "@/lib/store";
import { useEffect } from "react";

export default function DashboardPage() {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const { data: projects = [], isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: () => projectsApi.list(),
  });
  useEffect(() => {
    if (!user) authApi.me().then(setUser).catch(() => router.push("/login"));
  }, [user, setUser, router]);
  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b bg-white px-4 py-3 flex justify-between items-center">
        <h1 className="text-xl font-semibold">Agentic AI Platform</h1>
        <div className="flex items-center gap-4">
          <span className="text-sm text-gray-600">{user?.email}</span>
          <button
            type="button"
            onClick={() => {
              authApi.logout();
              setUser(null);
              router.push("/login");
            }}
            className="text-sm text-indigo-600 hover:text-indigo-800"
          >
            Logout
          </button>
        </div>
      </header>
      <main className="p-6 max-w-4xl mx-auto">
        <h2 className="text-lg font-medium text-gray-900 mb-4">Projects</h2>
        {isLoading ? (
          <p className="text-gray-500">Loading...</p>
        ) : (
          <ul className="space-y-2">
            {projects.map((p) => (
              <li key={p.id}>
                <Link href={"/projects/" + p.id} className="block rounded-lg border bg-white p-4 hover:bg-gray-50">
                  {p.name}
                </Link>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  );
}

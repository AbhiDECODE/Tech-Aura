'use client';

import Link from 'next/link';
import { BUSINESS_MODULES } from '@techaura/config';
import { StatusPill } from '@techaura/ui';
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  Cpu,
  Layers,
  Lock,
  ShieldCheck,
  Sparkles,
  Zap,
} from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

const CATEGORIES = ['all', 'core', 'intelligence', 'business', 'governance'] as const;

export default function LandingPage() {
  const [selectedCategory, setSelectedCategory] = useState<(typeof CATEGORIES)[number]>('all');

  const visibleModules =
    selectedCategory === 'all'
      ? BUSINESS_MODULES
      : BUSINESS_MODULES.filter((m) => m.category === selectedCategory);

  return (
    <div className="aura-grid-bg min-h-screen bg-[#050A18] text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-800/70 bg-[#050A18]/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-blue-500 to-violet-600 shadow-lg shadow-blue-950/60">
              <Sparkles className="h-4 w-4 text-white" />
            </div>
            <span className="font-display text-base font-bold tracking-wider text-white">
              TECH AURA
            </span>
          </Link>

          <nav className="hidden items-center gap-6 text-sm text-slate-300 md:flex">
            <a href="#modules" className="hover:text-white">
              OS Modules
            </a>
            <a href="#architecture" className="hover:text-white">
              Architecture
            </a>
            <Link href="/onboarding" className="hover:text-white">
              Onboarding
            </Link>
            <Link href="/dashboard" className="hover:text-white">
              Executive Shell
            </Link>
          </nav>

          <div className="flex items-center gap-2.5">
            <Button asChild variant="ghost" size="sm">
              <Link href="/login">Sign in</Link>
            </Button>
            <Button asChild size="sm">
              <Link href="/dashboard">
                Launch OS <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-24 px-6 py-16 lg:py-24">
        {/* Hero */}
        <section className="grid items-center gap-12 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-7">
            <div className="flex flex-wrap items-center gap-2">
              <StatusPill tone="info">Multi-Tenant Enterprise SaaS</StatusPill>
              <StatusPill tone="violet">AI-Native Business OS</StatusPill>
            </div>

            <h1 className="font-display text-4xl font-bold leading-[1.08] tracking-tight text-white sm:text-5xl lg:text-6xl">
              Run your entire company from{' '}
              <span className="bg-gradient-to-r from-blue-400 via-sky-300 to-violet-400 bg-clip-text text-transparent">
                one intelligent OS.
              </span>
            </h1>

            <p className="max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
              TECH AURA unifies finance, HR, CRM, marketing, operations, customer support, and
              autonomous AI agents inside a single PostgreSQL RLS-isolated command surface.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Button asChild size="lg" className="aura-glow-blue">
                <Link href="/dashboard">
                  Explore Executive Dashboard <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
              <Button asChild variant="outline" size="lg">
                <Link href="/onboarding">Start Organization Onboarding</Link>
              </Button>
              <Button asChild variant="ghost" size="lg">
                <Link href="/login">Sign In / Provision</Link>
              </Button>
            </div>

            <div className="grid grid-cols-3 gap-4 border-t border-slate-800/80 pt-6">
              <div>
                <div className="font-display text-2xl font-bold text-white">15+</div>
                <div className="text-xs text-slate-400">Unified OS modules</div>
              </div>
              <div>
                <div className="font-display text-2xl font-bold text-emerald-400">RLS</div>
                <div className="text-xs text-slate-400">Tenant-isolated data layer</div>
              </div>
              <div>
                <div className="font-display text-2xl font-bold text-violet-400">4 Providers</div>
                <div className="text-xs text-slate-400">Model-agnostic AI core</div>
              </div>
            </div>
          </div>

          {/* Interactive Preview Card */}
          <div className="lg:col-span-5">
            <Card className="border-blue-500/25 p-1">
              <div className="rounded-lg bg-[#070E21] p-5 space-y-5">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <div className="flex items-center gap-2">
                    <Cpu className="h-4 w-4 text-blue-400" />
                    <span className="font-display text-sm font-semibold text-white">
                      Live Telemetry Preview
                    </span>
                  </div>
                  <StatusPill tone="success">UI Preview Ready</StatusPill>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-800/80 bg-slate-900/70 p-3">
                    <span className="text-[11px] text-slate-400">Monthly Recurring Rev</span>
                    <div className="mt-1 font-display text-xl font-bold text-white">$482k</div>
                    <span className="text-[11px] text-emerald-400">+12.4% MoM</span>
                  </div>
                  <div className="rounded-lg border border-slate-800/80 bg-slate-900/70 p-3">
                    <span className="text-[11px] text-slate-400">Cash Runway</span>
                    <div className="mt-1 font-display text-xl font-bold text-white">28 mos</div>
                    <span className="text-[11px] text-blue-400">Net burn $214k</span>
                  </div>
                </div>

                <div className="space-y-2 rounded-lg border border-violet-500/25 bg-violet-950/20 p-3.5">
                  <div className="flex items-center gap-2 text-xs font-medium text-violet-200">
                    <Bot className="h-4 w-4 text-violet-400" />
                    AI CEO Recommendation
                  </div>
                  <p className="text-xs leading-relaxed text-slate-300">
                    Approve AWS Reserved Compute plan to reduce monthly infrastructure spend by
                    $4,100 with 95% confidence.
                  </p>
                </div>

                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span className="inline-flex items-center gap-1.5">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />3 pending approvals
                  </span>
                  <Link href="/dashboard" className="font-medium text-blue-400 hover:underline">
                    Open Workspace →
                  </Link>
                </div>
              </div>
            </Card>
          </div>
        </section>

        {/* Interactive Module Explorer */}
        <section id="modules" className="space-y-8">
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <Badge variant="violet">Unified Platform Surface</Badge>
              <h2 className="mt-2 font-display text-3xl font-bold text-white">
                Every department. One coherent shell.
              </h2>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {CATEGORIES.map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setSelectedCategory(cat)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium capitalize transition ${
                    selectedCategory === cat
                      ? 'bg-blue-600/25 text-blue-300 border border-blue-500/40'
                      : 'bg-slate-900/70 text-slate-400 border border-slate-800 hover:text-white'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {visibleModules.map((mod) => (
              <Link key={mod.id} href={mod.routePrefix} className="group">
                <Card className="h-full transition-transform duration-150 group-hover:-translate-y-0.5 group-hover:border-blue-500/40">
                  <CardHeader>
                    <div className="flex items-center justify-between gap-2">
                      <CardTitle className="text-white group-hover:text-blue-300">
                        {mod.name}
                      </CardTitle>
                      <Badge variant="outline" className="capitalize">
                        {mod.category}
                      </Badge>
                    </div>
                    <CardDescription>{mod.summary}</CardDescription>
                  </CardHeader>
                  <CardContent className="flex items-center justify-between text-xs text-slate-400">
                    <span>{mod.routePrefix}</span>
                    <ArrowRight className="h-3.5 w-3.5 text-blue-400 opacity-0 transition group-hover:opacity-100" />
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        </section>

        {/* Architecture Trust Pillars */}
        <section id="architecture" className="grid gap-6 md:grid-cols-3">
          <Card>
            <CardHeader>
              <ShieldCheck className="mb-2 h-6 w-6 text-emerald-400" />
              <CardTitle>PostgreSQL RLS Isolation</CardTitle>
              <CardDescription>
                Every tenant transaction binds `app.current_tenant_id`, backed by Supabase Auth JWT
                verification and tenant-prefixed storage.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader>
              <Zap className="mb-2 h-6 w-6 text-blue-400" />
              <CardTitle>Provider-Agnostic AI Core</CardTitle>
              <CardDescription>
                Route prompts across OpenAI, Anthropic, Gemini, or local mock adapters through one
                normalized Python &amp; TypeScript registry.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader>
              <Lock className="mb-2 h-6 w-6 text-violet-400" />
              <CardTitle>Human-in-the-Loop Governance</CardTitle>
              <CardDescription>
                High-risk financial, hiring, and autonomous agent actions route automatically to the
                unified Approvals &amp; Audit trail.
              </CardDescription>
            </CardHeader>
          </Card>
        </section>
      </main>

      <footer className="border-t border-slate-800/80 py-8">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-6 text-xs text-slate-500 sm:flex-row">
          <div className="flex items-center gap-2">
            <Layers className="h-4 w-4 text-blue-400" />
            <span>TECH AURA — AI Business Operating System (Frontend UI Preview)</span>
          </div>
          <div className="flex gap-4">
            <Link href="/login" className="hover:text-slate-300">
              Auth
            </Link>
            <Link href="/onboarding" className="hover:text-slate-300">
              Onboarding
            </Link>
            <Link href="/dashboard" className="hover:text-slate-300">
              Executive Dashboard
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

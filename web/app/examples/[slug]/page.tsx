import { promises as fs } from "fs";
import path from "path";
import Link from "next/link";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import NavBar from "@/components/NavBar";
import Footer from "@/components/Footer";
import examples from "@/data/examples.json";

export async function generateStaticParams() {
  return examples.map((e) => ({ slug: e.slug }));
}

export default async function ReviewPage({ params }: { params: { slug: string } }) {
  const { slug } = params;
  const meta = examples.find((e) => e.slug === slug);
  if (!meta) {
    return (
      <>
        <NavBar />
        <main className="mx-auto max-w-3xl px-6 py-16">
          <p>Review not found.</p>
        </main>
      </>
    );
  }
  const file = path.join(process.cwd(), "public", "examples", `${slug}.md`);
  const content = await fs.readFile(file, "utf-8");

  return (
    <>
      <NavBar />
      <main className="mx-auto max-w-3xl px-6 py-12">
        <Link href="/examples" className="text-sm text-muted hover:text-fg">
          ← Back to examples
        </Link>
        <div className="mt-4 mb-6 text-sm text-muted">
          {meta.owner}/<span className="text-fg">{meta.repo}</span> · PR #{meta.pr} ·
          band <b className="text-fg">{meta.band}</b>
          {meta.score != null && <> · score <b className="text-fg">{meta.score}</b></>}
        </div>
        <article className="markdown">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
        </article>
      </main>
      <Footer />
    </>
  );
}

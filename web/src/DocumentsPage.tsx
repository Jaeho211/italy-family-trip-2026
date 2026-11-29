import { useEffect, useState } from 'react';

type DocumentEntry = { title: string; html: string };
type Documents = Record<string, DocumentEntry>;
const base = import.meta.env.BASE_URL;

export default function DocumentsPage({ slug, anchor }: { slug: string; anchor?: string }) {
  const [documents, setDocuments] = useState<Documents | null>(null);
  const [error, setError] = useState('');
  useEffect(() => {
    const controller = new AbortController();
    fetch(base + 'data/documents.json', { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error('상세 자료를 불러오지 못했습니다.');
        return response.json() as Promise<Documents>;
      }).then(setDocuments).catch(reason => {
        if (reason?.name !== 'AbortError') setError(String(reason));
      });
    return () => controller.abort();
  }, []);
  const entry = documents?.[slug];
  useEffect(() => {
    if (entry && anchor) window.requestAnimationFrame(() => {
      let id = anchor;
      try { id = decodeURIComponent(anchor); } catch { /* keep literal */ }
      document.getElementById(id)?.scrollIntoView({ block: 'start' });
    });
  }, [entry, anchor]);
  return <main className="wrap document-page">
    <a href="#/" className="back-link">← 홈</a>
    {documents && <nav className="document-nav" aria-label="상세 여행 자료">
      {Object.entries(documents).map(([key, item]) => <a key={key} href={'#/docs/' + key}
        aria-current={key === slug ? 'page' : undefined}>{item.title}</a>)}
      <a href="#/restaurants">식당 찾기</a>
    </nav>}
    {error && <p role="alert">{error}</p>}
    {!error && !documents && <p role="status">상세 자료 불러오는 중…</p>}
    {documents && !entry && <p>자료를 찾을 수 없습니다.</p>}
    {entry && <article className="document-content" dangerouslySetInnerHTML={{ __html: entry.html }} />}
  </main>;
}

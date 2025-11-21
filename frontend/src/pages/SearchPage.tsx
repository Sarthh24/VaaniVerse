import React, { useState } from 'react';
import documentService, { BackendDocument } from '../services/documentService';
import { Link } from 'react-router-dom';

const SearchPage: React.FC = () => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<BackendDocument[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const data = await documentService.search(query);
      setResults(data);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Search Documents</h1>
        <p className="text-gray-600">Search across uploaded documents by file name or extracted text.</p>
      </div>

      <form onSubmit={onSearch} className="flex gap-3">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Type a keyword..."
          className="input-field flex-1"
        />
        <button type="submit" className="btn-primary">Search</button>
      </form>

      {loading && (
        <div className="min-h-[100px] flex items-center justify-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
        </div>
      )}

      {error && <div className="text-red-600">{error}</div>}

      {!loading && results.length > 0 && (
        <div className="card">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Results</h2>
          <ul className="divide-y divide-gray-100">
            {results.map((d) => (
              <li key={d.id} className="py-4 flex items-center justify-between">
                <div>
                  <div className="font-medium text-gray-900">{d.name}</div>
                  <div className="text-sm text-gray-500">{new Date(d.created_at).toLocaleString()}</div>
                </div>
                <Link to={`/document/${d.id}`} className="text-primary-600 hover:text-primary-800">Open</Link>
              </li>
            ))}
          </ul>
        </div>
      )}

      {!loading && !error && results.length === 0 && query && (
        <div className="text-gray-600">No results found.</div>
      )}
    </div>
  );
};

export default SearchPage;

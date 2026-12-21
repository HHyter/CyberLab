import { useRef, useState } from 'react';
import { ConfirmDialog } from '../../components/ui/Dialog.jsx';
import { api } from '../../services/api.js';
import { errorMessage } from '../../utils/errors.js';
import { runSingleFlight } from '../../utils/actions.js';

/** @param {{groups: import('../../types').AssetGroupRecord[], tags: import('../../types').AssetTagRecord[], onChanged: () => Promise<void>}} props */
export default function AssetTaxonomyManager({ groups, tags, onChanged }) {
  const [groupName, setGroupName] = useState('');
  const [groupDescription, setGroupDescription] = useState('');
  const [editingGroupId, setEditingGroupId] = useState(/** @type {number|null} */ (null));
  const [tagName, setTagName] = useState('');
  const [editingTagId, setEditingTagId] = useState(/** @type {number|null} */ (null));
  const [pendingDelete, setPendingDelete] = useState(/** @type {{kind:'group'|'tag', id:number, name:string}|null} */ (null));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const locksRef = useRef(new Set());

  /** @param {import('../../types').AssetGroupRecord} group */
  function beginGroupEdit(group) {
    setEditingGroupId(group.id);
    setGroupName(group.name);
    setGroupDescription(group.description || '');
    setError('');
    setNotice('');
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function saveGroup(event) {
    event.preventDefault();
    await runSingleFlight(locksRef.current, 'group-save', async () => {
      setBusy(true); setError(''); setNotice('');
      try {
        await api(editingGroupId ? `/api/v1/inventory/asset-groups/${editingGroupId}` : '/api/v1/inventory/asset-groups', {
          method: editingGroupId ? 'PATCH' : 'POST',
          body: JSON.stringify({ name: groupName.trim(), description: groupDescription.trim() || null }),
        });
        setNotice(editingGroupId ? 'Asset group updated.' : 'Asset group created.');
        setEditingGroupId(null); setGroupName(''); setGroupDescription('');
        await onChanged();
      } catch (reason) { setError(errorMessage(reason, 'The asset group could not be saved.')); }
      finally { setBusy(false); }
    });
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function saveTag(event) {
    event.preventDefault();
    await runSingleFlight(locksRef.current, 'tag-save', async () => {
      setBusy(true); setError(''); setNotice('');
      try {
        await api(editingTagId ? `/api/v1/inventory/asset-tags/${editingTagId}` : '/api/v1/inventory/asset-tags', {
          method: editingTagId ? 'PATCH' : 'POST', body: JSON.stringify({ name: tagName.trim() }),
        });
        setNotice(editingTagId ? 'Asset tag updated.' : 'Asset tag created.');
        setEditingTagId(null); setTagName('');
        await onChanged();
      } catch (reason) { setError(errorMessage(reason, 'The asset tag could not be saved.')); }
      finally { setBusy(false); }
    });
  }

  async function deleteTaxonomy() {
    if (!pendingDelete || busy) return;
    const target = pendingDelete;
    await runSingleFlight(locksRef.current, `delete:${target.kind}:${target.id}`, async () => {
      setBusy(true); setError(''); setNotice('');
      try {
        const path = target.kind === 'group' ? 'asset-groups' : 'asset-tags';
        await api(`/api/v1/inventory/${path}/${target.id}`, { method: 'DELETE' });
        setNotice(`${target.kind === 'group' ? 'Asset group' : 'Asset tag'} deleted.`);
        setPendingDelete(null);
        if (target.kind === 'group' && editingGroupId === target.id) { setEditingGroupId(null); setGroupName(''); setGroupDescription(''); }
        if (target.kind === 'tag' && editingTagId === target.id) { setEditingTagId(null); setTagName(''); }
        await onChanged();
      } catch (reason) { setError(errorMessage(reason, 'The selected group or tag could not be deleted.')); }
      finally { setBusy(false); }
    });
  }

  return <section className="slice-panel" aria-labelledby="asset-taxonomy-title">
    <div className="slice-panel-heading"><div><h2 id="asset-taxonomy-title">Asset groups and tags</h2><p>Manage reusable labels. Assigned groups and tags must be removed from assets before deletion.</p></div></div>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    {notice && <div className="slice-success" role="status">{notice}</div>}
    <div className="slice-taxonomy-grid">
      <div>
        <h3>Groups</h3>
        <form className="slice-form" onSubmit={saveGroup}>
          <label>Group name<input required minLength={1} maxLength={120} value={groupName} onChange={(event) => setGroupName(event.target.value)} /></label>
          <label>Description<input maxLength={2000} value={groupDescription} onChange={(event) => setGroupDescription(event.target.value)} /></label>
          <div className="slice-dialog-actions"><button className="slice-primary" disabled={busy}>{busy ? 'Saving…' : editingGroupId ? 'Save group' : 'Create group'}</button>{editingGroupId && <button type="button" className="slice-button" disabled={busy} onClick={() => { setEditingGroupId(null); setGroupName(''); setGroupDescription(''); }}>Cancel edit</button>}</div>
        </form>
        <ul className="slice-taxonomy-list">{groups.map((group) => <li key={group.id}><span><strong>{group.name}</strong>{group.description && <small>{group.description}</small>}</span><button className="slice-link" type="button" disabled={busy} onClick={() => beginGroupEdit(group)}>Edit</button><button className="slice-link danger" type="button" disabled={busy} onClick={() => setPendingDelete({ kind: 'group', id: group.id, name: group.name })}>Delete</button></li>)}</ul>
        {!groups.length && <p className="slice-state">No asset groups have been created.</p>}
      </div>
      <div>
        <h3>Tags</h3>
        <form className="slice-form" onSubmit={saveTag}>
          <label>Tag name<input required minLength={1} maxLength={64} value={tagName} onChange={(event) => setTagName(event.target.value)} /></label>
          <div className="slice-dialog-actions"><button className="slice-primary" disabled={busy}>{busy ? 'Saving…' : editingTagId ? 'Save tag' : 'Create tag'}</button>{editingTagId && <button type="button" className="slice-button" disabled={busy} onClick={() => { setEditingTagId(null); setTagName(''); }}>Cancel edit</button>}</div>
        </form>
        <ul className="slice-taxonomy-list">{tags.map((tag) => <li key={tag.id}><strong>{tag.name}</strong><button className="slice-link" type="button" disabled={busy} onClick={() => { setEditingTagId(tag.id); setTagName(tag.name); setError(''); setNotice(''); }}>Edit</button><button className="slice-link danger" type="button" disabled={busy} onClick={() => setPendingDelete({ kind: 'tag', id: tag.id, name: tag.name })}>Delete</button></li>)}</ul>
        {!tags.length && <p className="slice-state">No asset tags have been created.</p>}
      </div>
    </div>
    <ConfirmDialog open={Boolean(pendingDelete)} title={`Delete asset ${pendingDelete?.kind || 'label'}`} message={pendingDelete ? `Delete ${pendingDelete.name}? The API will refuse this while any asset still uses it.` : ''} confirmLabel="Delete label" busy={busy} onCancel={() => setPendingDelete(null)} onConfirm={deleteTaxonomy} />
  </section>;
}

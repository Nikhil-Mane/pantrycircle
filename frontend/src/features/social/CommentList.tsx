import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { RemoveContentButton } from '../admin/RemoveContentButton';
import type { Comment } from './api';

export function CommentList({ comments }: { comments: Comment[] }) {
  const { t, i18n } = useTranslation();
  const format = new Intl.DateTimeFormat(i18n.language, {
    dateStyle: 'medium',
    timeStyle: 'short',
  });

  if (comments.length === 0) return <p>{t('social.noComments')}</p>;

  return (
    <ul className="divide-y divide-line">
      {comments.map((comment) => (
        <li key={comment.id} className="flex flex-col items-start gap-1.5 py-4">
          <p className="flex flex-wrap items-center gap-2 font-bold">
            {comment.author_avatar_url && (
              <img
                src={comment.author_avatar_url}
                alt=""
                width="28"
                height="28"
                className="size-7 rounded-full object-cover"
              />
            )}
            <Link to={`/u/${comment.author_username}`}>{comment.author_username}</Link>
            <time className="text-xs font-normal text-muted" dateTime={comment.created_at}>
              {format.format(new Date(comment.created_at))}
            </time>
          </p>
          {/* Rendered as text, so markup typed into a comment is never run. */}
          <p className="wrap-anywhere whitespace-pre-line">{comment.body}</p>
          {comment.status === 'pending' && <p className="badge">{t('moderation.commentHeld')}</p>}
          <RemoveContentButton type="comment" id={comment.id} />
        </li>
      ))}
    </ul>
  );
}

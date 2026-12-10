import { DataTable } from "@/components";
import { formatScore } from "@/utils/format";
import styles from "./RankingTable.module.css";

/**
 * Ranked services with a bar showing each score relative to the best one.
 * @param {{ entries: { rank: number, service: string, score: number }[] }} props
 */
export function RankingTable({ entries }) {
  const best = Math.max(...entries.map((entry) => entry.score), Number.EPSILON);
  const columns = [
    { key: "rank", header: "Rank", render: (row) => <strong>#{row.rank}</strong> },
    { key: "service", header: "Service" },
    {
      key: "score",
      header: "Score",
      render: (row) => (
        <div className={styles.scoreCell}>
          <div className={styles.track}>
            <div
              className={styles.bar}
              style={{ width: `${Math.max(0, Math.min(100, (row.score / best) * 100))}%` }}
            />
          </div>
          <span className={styles.value}>{formatScore(row.score)}</span>
        </div>
      ),
    },
  ];
  return <DataTable columns={columns} rows={entries} rowKey="service" />;
}

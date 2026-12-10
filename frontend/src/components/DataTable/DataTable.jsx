import { classNames } from "@/utils/classNames";
import styles from "./DataTable.module.css";

/**
 * Generic table driven by a column list.
 *
 *   columns = [{ key: "name", header: "Name", render: (row) => <b>{row.name}</b>, align: "right" }]
 *
 * @param {{ columns: { key: string, header: string, render?: (row: any) => any, align?: "left" | "right" }[],
 *           rows: any[], rowKey: string | ((row: any) => string),
 *           onRowClick?: (row: any) => void, emptyMessage?: string }} props
 */
export function DataTable({ columns, rows, rowKey, onRowClick, emptyMessage = "No data." }) {
  const getKey = typeof rowKey === "function" ? rowKey : (row) => row[rowKey];

  return (
    <div className={styles.wrapper}>
      <table className={styles.table}>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key} className={column.align === "right" ? styles.right : undefined}>
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 && (
            <tr>
              <td colSpan={columns.length} className={styles.empty}>
                {emptyMessage}
              </td>
            </tr>
          )}
          {rows.map((row) => (
            <tr
              key={getKey(row)}
              className={classNames(onRowClick && styles.clickable)}
              onClick={onRowClick ? () => onRowClick(row) : undefined}
            >
              {columns.map((column) => (
                <td
                  key={column.key}
                  className={column.align === "right" ? styles.right : undefined}
                >
                  {column.render ? column.render(row) : row[column.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

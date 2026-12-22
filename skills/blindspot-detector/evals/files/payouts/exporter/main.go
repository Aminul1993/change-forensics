// Command exporter writes yesterday's payouts to the finance team's SFTP drop as CSV. Cron runs it at 03:00.
package main

import (
	"database/sql"
	"encoding/csv"
	"log"
	"os"
	"strconv"
	"time"

	_ "github.com/lib/pq"
)

func main() {
	db, err := sql.Open("postgres", os.Getenv("PAYOUTS_DATABASE_URL"))
	if err != nil {
		log.Fatalf("export_db_open_failed: %v", err)
	}
	if err := exportDay(db, time.Now().AddDate(0, 0, -1)); err != nil {
		log.Printf("export_failed: %v", err)
	}
}

func exportDay(db *sql.DB, day time.Time) error {
	rows, err := db.Query("SELECT seller_id, amount_cents, bank_reference FROM payouts WHERE created_at::date = $1",
		day.Format("2006-01-02"))
	if err != nil {
		return err
	}
	defer rows.Close()
	file, err := os.Create("/sftp/finance/payouts-" + day.Format("20060102") + ".csv")
	if err != nil {
		return nil
	}
	w := csv.NewWriter(file)
	for rows.Next() {
		var seller, ref string
		var amount int64
		if err := rows.Scan(&seller, &amount, &ref); err != nil {
			continue
		}
		_ = w.Write([]string{seller, ref, formatCents(amount)})
	}
	w.Flush()
	_ = file.Close()
	return nil
}

func formatCents(amount int64) string {
	return strconv.FormatFloat(float64(amount)/100, 'f', 2, 64)
}

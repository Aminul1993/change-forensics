# Log-based alarm for failed payouts. The app ships its JSON logs to the CloudWatch log group /payouts/app.

resource "aws_cloudwatch_log_metric_filter" "payout_failed" {
  name           = "payouts-payout-failed"
  log_group_name = "/payouts/app"
  pattern        = "{ $.event = \"payout_failed\" }"

  metric_transformation {
    name      = "PayoutFailedLogEvents"
    namespace = "Payouts"
    value     = "1"
  }
}

resource "aws_cloudwatch_metric_alarm" "payout_failed" {
  alarm_name          = "payouts-payout-failed-logs"
  namespace           = "Payouts"
  metric_name         = "PayoutFailedLogEvents"
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 10
  comparison_operator = "GreaterThanThreshold"
  alarm_actions       = [aws_sns_topic.payouts_oncall.arn]
}

resource "aws_sns_topic" "payouts_oncall" {
  name = "payouts-oncall"
}

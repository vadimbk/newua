-- SalesDrive order queue (catalog/controller/extension/module/salesdrive.php).
-- One row per order since the queue went live; older orders are never resent.
-- status: pending (queued, not tried) | sending (claimed by a push) | sent | error (retry at next_attempt_at)
--         | failed (gave up, the store got one e-mail).
-- payload: the /handler/ request built on the first attempt; every retry resends it unchanged.
CREATE TABLE IF NOT EXISTS `oc_salesdrive_order` (
  `order_id` int(11) NOT NULL,
  `sd_order_id` int(11) DEFAULT NULL,
  `status` enum('pending','sending','sent','error','failed') NOT NULL DEFAULT 'pending',
  `attempts` int(11) NOT NULL DEFAULT 0,
  `last_error` text DEFAULT NULL,
  `payload` mediumtext DEFAULT NULL,
  `next_attempt_at` datetime DEFAULT NULL,
  `created_at` datetime NOT NULL,
  `updated_at` datetime NOT NULL,
  PRIMARY KEY (`order_id`),
  KEY `status` (`status`),
  KEY `sd_order_id` (`sd_order_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Settings outside the module code 'module_salesdrive', which the module admin form rewrites on save.
-- Values are filled per site, never committed:
--   salesdrive_queue_cron_key   random secret for the cron URL
--   salesdrive_queue_api_key    SalesDrive API key (read API, lookup by externalId)
--   salesdrive_queue_alert_email  optional; empty = config_email

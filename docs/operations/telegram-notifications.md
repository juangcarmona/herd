# Telegram group notifications

This opt-in operator integration sends notices to one private Telegram group. It
does not add an agent capability, process incoming commands after pairing, invoke
inference or authorize household actions. Creating a bot or pairing a group does
not enable a timer. The gateway, agent isolation and existing assessment schedule
remain unchanged.

## Pair and verify

Create a dedicated bot with Telegram's [BotFather](https://t.me/BotFather). Keep
group privacy enabled. Add the bot to a private group as an ordinary member,
without administrator rights. On Bastion, run:

```bash
python3 run/telegram_notifications.py pair
```

Enter the token at the hidden prompt; never put it in a shell argument, repository
or shared log. The program validates the bot and refuses an existing webhook.
Send the displayed one-time `/herd_pair@botname` command in the target group within
ten minutes. The command binds this bot to the group in which you send it. A fresh
human message is required; forwarded messages and anonymous senders are rejected.
Successful pairing saves `~/.config/herd/telegram/config.json` with mode 0600 under
a mode-0700 directory and sends a connection test. The pairing listener then exits.
Telegram acceptance and actual receipt on the phone are separate checks.

For supervised provisioning, `--token-file` accepts an operator-owned mode-0600
JSON file containing `botToken`; remove that temporary file after pairing. No
credential is exposed to agents or the operator console. Do not copy the existing
configuration to retarget delivery: preserve it privately, remove the old pairing
and perform a fresh pairing for the replacement group.

```bash
python3 run/telegram_notifications.py test
```

## Optional daily assessment delivery

This sends the existing Suricata report to the group, including its generated
assessment text. All members can read it. Enable this source only for a group
whose members should receive infrastructure assessments. Reports can contain
cached observations and model errors. Telegram cloud groups are not end-to-end
encrypted. See [Telegram encryption](https://telegram.org/faq#q-how-do-you-encrypt-data).

After reviewing and verifying the candidate, install its sender and timer:

```bash
install -d -m 700 ~/.local/share/herd/telegram-notifications
install -m 700 run/telegram_notifications.py ~/.local/share/herd/telegram-notifications/
install -d -m 700 ~/.local/state/herd-runtime/telegram
install -m 600 deployments/systemd/herd-telegram-notifications.service ~/.config/systemd/user/
install -m 600 deployments/systemd/herd-telegram-notifications.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now herd-telegram-notifications.timer
```

Every five minutes the sender checks the private existing assessment file. It
sends only reports written after pairing; reports already recorded as delivered
are skipped. Before every send it revalidates the exact destination as a private
group; making the paired supergroup public stops delivery. It does not rerun
Suricata or read the infrastructure itself. A failed
send is retried on a later timer tick. Telegram may receive a duplicate if a send
succeeds but its response or local receipt is lost; exactly-once delivery is not
claimed. Only the latest report is retained by the existing assessment producer,
so this integration is not a historical outbox. Oversized answers are truncated
to fit one Telegram message. No raw answer or token is written to journal logs.

Check `systemctl --user status herd-telegram-notifications.timer` and the service
journal. A healthy timer proves scheduling, not phone receipt. To stop delivery:

```bash
systemctl --user disable --now herd-telegram-notifications.timer
```

Stopping this integration does not stop the existing daily assessment or agents.
To revoke access, revoke the token through BotFather and remove the private
configuration. Future CFP discovery, conversations and household commands are
separate work and are not implemented by this sender.

# Pause test worksheet

Fill everything above the line before the pause. Fill the rest after.

```text
Business:
Campaign to pause:
Its daily spend:
Owner's yes (who, date):

Log source (call tracking / shop orders):
Before window:            to
Pause window:             to          (14 days minimum)
After window (optional):  to

Main measure (orders per day / inbound calls per day / new customers per day):
Decision rule, written now:
  "If <main measure> during the pause stays inside the normal weekly range of the
   before window, the campaign does not bring extra <orders/calls>."

Value of one extra order or call (margin, not revenue):
Things that must not change during the test (prices, promos, other campaigns, site):
Known calendar effects in the window (holidays, weather, school breaks):
------------------------------------------------------------------
Readout attached: yes / no
Normal weekly range, main measure:
Pause window value:
Verdict: Brings sales / Brings some / Does not / Can't tell
Extra per day (before minus during):
Cost per extra = daily spend / extra per day =
Worth it? (cost per extra vs value of one):
Decision and date:
```

Staff numbers, test calls and the business's own lines go into an exclude file (`--exclude`), one number per line, so they do not count as customers.

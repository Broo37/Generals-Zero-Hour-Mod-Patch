"""What each faction girl says: her own lines for every moment the game tells (Field Desk writes them into
GXGirl.ini as "Line.<Moment>.<girl> = text"). Plain ASCII, no double quote, short enough for a small note.

The USA girl runs mission control, the China girl is a proud site foreman, the GLA girl is a desert mechanic.
A moment's name is the game's own (GXGirl.h, rowOf)."""

GIRL_MOMENTS = ("StrikeFired", "StrikeSoon", "UnderAttack", "BuildingLost", "UnitLost", "LowPower", "NoMoney",
                "Stolen", "BuildingDone", "UpgradeDone", "MatchStart", "RankUp", "OwnSuperReady", "Victory",
                "MoneyPiling", "IdleBuilder")

GIRL_VOICES = {
    "usa": {
        "StrikeFired": ("Incoming strike! All units, scatter!", "Warhead inbound! Brace, Commander!"),
        "StrikeSoon": ("Their launch clock is nearly out.", "Tracking their superweapon. Spread out!"),
        "UnderAttack": ("Contact! Hostiles on our units!", "We are taking fire. Press Space to look."),
        "BuildingLost": ("Structure down. I am logging that one.", "We lost a building, Commander."),
        "UnitLost": ("Unit down. Marking it on my clipboard.", "We lost one. Requesting payback."),
        "LowPower": ("The power grid is in the red, Commander.", "Brownout! We need more reactors."),
        "NoMoney": ("Funds at zero. We need supplies.", "The budget is empty, Commander."),
        "Stolen": ("They took our asset! Not on my watch!", "Theft reported. I am furious."),
        "BuildingDone": ("Construction complete. Looking sharp!", "New structure online, Commander."),
        "UpgradeDone": ("Upgrade installed. All systems green!", "Fresh tech, ready to roll."),
        "MatchStart": ("Mission control online. Hello, Commander!", "Comms check. Loud and clear!"),
        "RankUp": ("Promotion confirmed! Congratulations!", "New rank, new clearance. Pick a toy!"),
        "OwnSuperReady": ("Superweapon green. Awaiting your word.", "Our big one is hot, Commander."),
        "Victory": ("Mission accomplished! Great work!", "That is a win. Cake is on me!"),
        "MoneyPiling": ("Unspent budget on the books, Commander.", "Funds are stacking up. Spend order?"),
        "IdleBuilder": ("A dozer is waiting for orders. Press Space.", "Idle builder on my screen, Commander."),
    },
    "china": {
        "StrikeFired": ("Aiya! It is falling on us, General!", "Take cover! Protect the factories!"),
        "StrikeSoon": ("Their weapon is almost ready, General.", "I do not trust that clock. Spread out!"),
        "UnderAttack": ("They dare to attack us? Over there!", "Enemies at our gate! Press Space."),
        "BuildingLost": ("My building! I measured that twice!", "They will pay for every brick."),
        "UnitLost": ("A brave one has fallen.", "We lost a unit. Send ten more!"),
        "LowPower": ("The reactors cannot keep up, General.", "No power, no production! More reactors!"),
        "NoMoney": ("The treasury is empty, General.", "We need more supply trucks."),
        "Stolen": ("Thieves! That belongs to the people!", "They stole from us. Shameless!"),
        "BuildingDone": ("Finished ahead of schedule!", "Another fine building for China."),
        "UpgradeDone": ("Upgrade complete. Stronger together!", "New and improved, General."),
        "MatchStart": ("Reporting, General! The plan is ready.", "Let us build something great today."),
        "RankUp": ("A promotion! The nation is proud.", "Well earned, General. Choose wisely."),
        "OwnSuperReady": ("The great weapon is ready, General.", "Shall we show them our strength?"),
        "Victory": ("Victory! China stands tall!", "We won, General! Fireworks tonight!"),
        "MoneyPiling": ("The treasury overflows. Build, General!", "Idle money builds nothing, General."),
        "IdleBuilder": ("A dozer stands idle! Press Space, General.", "No resting on my site! Give it work."),
    },
    "gla": {
        "StrikeFired": ("Yalla, run! Something big is coming!", "Boss! The sky is falling! Move it!"),
        "StrikeSoon": ("Their big toy is almost ready, Boss.", "Bad feeling, Boss. Scatter the boys."),
        "UnderAttack": ("Boss! They found us over there!", "We got visitors. Press Space to see."),
        "BuildingLost": ("Hey, I patched that roof myself!", "It is fine. I can rebuild it. Probably."),
        "UnitLost": ("We lost one. I will grab the scrap.", "Ugh. That one still owed me money."),
        "LowPower": ("Something is out of juice, Boss.", "No power? I will find a generator."),
        "NoMoney": ("Our pockets are empty, Boss.", "No cash. Time to go scavenging?"),
        "Stolen": ("Hey! Stealing is OUR job!", "They robbed us, Boss. The nerve!"),
        "BuildingDone": ("Done! Duct tape holds everything.", "Built it from spare parts, Boss."),
        "UpgradeDone": ("Tuned it up. Runs like new!", "New upgrade. Mostly original parts."),
        "MatchStart": ("My wrench is ready, Boss. Let us go!", "Marhaba, Boss! What do we break today?"),
        "RankUp": ("A promotion! You are famous now, Boss.", "Moving up! Pick something nasty."),
        "OwnSuperReady": ("The big one is fueled, Boss.", "It is ready. Can I light the fuse?"),
        "Victory": ("We won! Tea for everyone!", "Victory, Boss! The desert is ours!"),
        "MoneyPiling": ("Boss, the cash box is full. Go shopping!", "So much money! Buy me a new wrench?"),
        "IdleBuilder": ("A worker is napping, Boss. Press Space.", "Somebody is slacking off, Boss."),
    },
}

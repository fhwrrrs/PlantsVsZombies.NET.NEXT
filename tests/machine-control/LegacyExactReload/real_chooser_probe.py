"""Harness-only checks for the first uncommitted native chooser. The caller supplies
the genuine worker declaration and holds its ordinary isolated session. Does not
simulate combat, change the plan, or count expected failures as played rounds."""
def probe(host,ask,line,start,before,report,*,bound_ticket,budget):
    accepted=host._configure_legacy_roster
    plan=host._legacy_roster_plan(line)
    base,changes=plan["base"],plan["changes"]
    tail=[int(plan["preserve"]),len(base),*base,len(changes),*[i for w,ts in sorted(changes.items()) for i in (w,len(ts),*ts)]]
    fields=[start["boardSession"],bound_ticket,budget,start["epoch"],start["tick"],start["round"]]
    cmd="avz-legacy-exact-roster-config-bound"
    def deny(name,header,expected):
        out=ask(cmd,*header,*tail)
        if out!={"ok":False,"error":expected}:raise AssertionError((name,out))
        report(dict(kind="native-negative",case=name,error=expected))
    for i,n,bad,err in ((0,"board",fields[0]+1,"legacy-roster-stale-chooser-ticket"),
                        (1,"ticket",0,"legacy-roster-stale-chooser-ticket"),
                        (2,"budget",21,"legacy-roster-not-natural-next-chooser"),
                        (3,"epoch",fields[3]+1,"private-exact-roster-stale"),
                        (4,"tick",fields[4]+1,"private-exact-roster-stale"),
                        (5,"round",fields[5]+1,"private-exact-roster-stale")):
        h=fields.copy();h[i]=bad;deny(n,h,err)
        assert host._legacy_roster_current(ask,start)==before
    intended=accepted(ask,line,start,before,report,bound_ticket=bound_ticket,budget=budget)
    fresh=host._preview_roster(ask,.001)[1]
    assert fresh>bound_ticket
    deny("stale-after-commit",fields,"legacy-roster-stale-chooser-ticket")
    fields[1]=fresh
    deny("duplicate-even-with-fresh-ticket",fields,"legacy-roster-not-natural-next-chooser")
    assert host._legacy_roster_current(ask,start)["sha256"]==intended["sha256"]
    return intended

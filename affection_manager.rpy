
init -1 python in mas_affpopup:
    import store

    import re
    _OP_RE = re.compile(r"^(\d+)([*^])(\d+)$")
    # a number, then "+" then another number (e.g. 5+3)
    _PLUS_RE = re.compile(r"^(\d+)\+(\d+)$")


    MAX_AFF = 1000000.0
    MIN_AFF = -1000000.0

    # biggest amount the player can type in one go
    MAX_AMOUNT = 1000000

    # If True: shows "Manage affection" in Talk > "Hey Monika...". If "False" then it won't. Requires restart.
    SHOW_IN_TALK_MENU = True

    seen_power_speech = False

    session_adds = []

    def total():
        """
        Everything added through this popup in the current session.
        """
        return sum(session_adds)

    def last():
        """
        The most recent amount added through this mod (0 if none).
        """
        if session_adds:
            return session_adds[-1]
        return 0.0

    def parse_amount(text):
        """
        Turns what the player typed into an int.

        IN:
            text - str, False (Nevermind button), None or ""

        OUT:
            int - amount (0 if empty, cancelled or invalid)
        """
        if not text:
            return 0

        text = text.strip()
        try:
            value = int(text)
        except ValueError:
            return 0   # empty, "-" alone, or anything invalid

        return max(min(value, MAX_AMOUNT), -MAX_AMOUNT)


    def parse_operation(text):
        if not text:
            return None

        match = _OP_RE.match(text.strip())
        if match is None:
            return None

        return int(match.group(1)), match.group(2), int(match.group(3))

    def remove_amount(amount):
        left = float(amount)
        removed = _remove(left)

        if removed > 0.0:
            left = removed
            while left > 0.000001 and session_adds:
                if session_adds[-1] <= left + 0.000001:
                    left -= session_adds.pop()
                else:
                    session_adds[-1] -= left
                    left = 0.0
        return removed

    def _find_setter():
        ns = store.mas_affection

        setter = getattr(ns, "__set_aff", None)
        if setter is not None:
            return setter

        for name in dir(ns):
            if name.endswith("__set_aff"):
                return getattr(ns, name)
        return None

    def _set_affection(value, reason):
        setter = _find_setter()
        if setter is None:
            return False

        try:
            setter(value, reason)
        except Exception:
            return False

        return True

    def _shift(delta, reason):
        before = store._mas_getAffection()
        target = max(min(before + delta, MAX_AFF), MIN_AFF)

        if target == before:
            return 0.0

        if not _set_affection(target, reason):
            return 0.0

        store.mas_updateAffectionExp()
        return store._mas_getAffection() - before

    def give(amount):
        """
        Adds affection with no daily/bypass limit and remembers how much was added

        OUT:
            float - affection really added
        """
        added = max(_shift(float(amount), "AFFPOPUP ADD"), 0.0)

        if added > 0.0:
            session_adds.append(added)
        return added

    def _remove(amount):
        if amount <= 0.0:
            return 0.0

        return max(-_shift(-float(amount), "AFFPOPUP REMOVE"), 0.0)

    def remove_all():
        """
        Removes ONLY the affection added through this mod in the
        current session (all of it). Nothing else is touched.

        OUT:
            float - affection really removed
        """
        amount = total()
        removed = _remove(amount)

        # keep the list if nothing could be removed, so it can be retried
        if removed > 0.0 or amount <= 0.0:
            del session_adds[:]
        return removed

    def remove_last():
        """
        Removes ONLY the most recent amount added through this mod in
        the current session. Nothing else is touched.

        OUT:
            float - affection really removed
        """
        if not session_adds:
            return 0.0

        removed = _remove(session_adds[-1])
        if removed > 0.0:
            session_adds.pop()
        return removed

    def fmt(value):
        """
        Short text for showing an affection amount.
        """
        text = "{0:.2f}".format(value).rstrip("0").rstrip(".")
        return text or "0"

# All dialogue starts here, so if you're reading this to change something, line 179!

label mas_affpopup_add:
    $ affpopup_text = mas_input(
        "How much affection are you adding, [player]?",
        allow="0123456789-*^+",
        length=7,
        screen_kwargs={"use_return_button": True, "return_button_value": False}
    )
    $ affpopup_amount = mas_affpopup.parse_amount(affpopup_text)
    $ affpopup_op = mas_affpopup.parse_operation(affpopup_text)
    if affpopup_op is not None:
        $ affpopup_a, affpopup_sym, affpopup_b = affpopup_op

        if affpopup_sym == "^":
            m 1etc "[affpopup_a] to the power of [affpopup_b]?{w=1.5}{nw}"
        else:
            m 1etc "[affpopup_a] times [affpopup_b]?{w=1.5}{nw}"

        m 2dsc "I'm sorry, I don't think I can code that well yet..."
        m 3hua "Maybe I'll be able to calculate equations someday, so please be patient!"
        $ del affpopup_a, affpopup_sym, affpopup_b

    elif affpopup_text and mas_affpopup._PLUS_RE.match(affpopup_text.strip()):
        $ _m = mas_affpopup._PLUS_RE.match(affpopup_text.strip())
        $ affpopup_a, affpopup_b = int(_m.group(1)), int(_m.group(2))

        m 1etc "[affpopup_a] plus [affpopup_b]?{w=1.5}{nw}"
        m 2dsc "I'm not a calculator..."
        m 3hua "Could you just give me a number instead of an equation, [player]?"

        $ del _m, affpopup_a, affpopup_b

    elif affpopup_text in ("^", "*", "+"):
        m 2etc "What?"
        m 1eksdla "You need to put in a number, [player]!"

    elif affpopup_text and affpopup_text.endswith("*"):
        $ affpopup_num = affpopup_text.rstrip("*^")

        m 1etc "What? [affpopup_num] times what?"
        m 1eka "I'm not a calculator, [player]... just tell me a plain number~"

        $ del affpopup_num

    elif affpopup_text and affpopup_text.endswith("^"):
        $ affpopup_num = affpopup_text.rstrip("*^")

        if mas_affpopup.seen_power_speech:
            m 2esc "I already told you, [player]... I can't do that."
        else:
            if affpopup_num:
                m 1etc "What? [affpopup_num] to the power of what?"
            else:
                m 1etc "What? To the power of what?"
            m 3rksdla "Oh...{w=0.25} First of all...{w=1.5}{nw}"
            m 2esc "I don't think my programming skills are {i}that{/i} good yet..."
            m 4hksdlb "Plus think of all the math I'd have to do!"
            m 2eksdla "And that's not even the crazy part yet..."
            m 1etc "Just think... what's ten to the power of three?"
            m 1wuo "A thousand!"
            m 1wuo "That's {i}really{/i} big!"
            m 2esc "I'm sorry, but I don't think I could do this."
            $ mas_affpopup.seen_power_speech = True

        $ del affpopup_num
    elif affpopup_amount == 0:
        m 1eua "Okay, no changes then~"

    elif affpopup_amount < 0:
        if _mas_getAffection() > mas_affpopup.MIN_AFF:
            m 2eksdlc "Removing!?{w=1}{nw}"
            m 4ekd "Are you sure...{w=0.5}?{nw}"
            $ _history_list.pop()
            menu:
                m "Are you sure...{w=0.5}?{fast}"

                "Yes, remove it":
                    $ affpopup_taken = mas_affpopup.remove_amount(-affpopup_amount)
                    $ affpopup_taken_txt = mas_affpopup.fmt(affpopup_taken)
                    $ affpopup_now = int(_mas_getAffection())
                    m 2ekc "Okay... removed [affpopup_taken_txt] affection. {i}(Your affection with [m_name] is [affpopup_now]!){/i}"
                    $ del affpopup_taken, affpopup_taken_txt, affpopup_now

                "No, keep it":
                    m 1hua "Phew...{w=0.5} I'm glad you changed your mind, [player]!"
        else:
            m 1ekc "It can't go any lower than 0, [player]..."
            m 2ektuc "You weren't going to remove something you didn't add, right?!"
            m 2dkc "..."
            m 2ekc "Just add more again, okay...?"
            $ affpopup_now = int(_mas_getAffection())
            show monika 2dkc
            "{i}({b}You{/b} removed [affpopup_taken_txt] affection. Your affection with [m_name] is [affpopup_now]!){/i}"
            $ del affpopup_now

    else:
        $ affpopup_given = mas_affpopup.give(affpopup_amount)
        $ affpopup_given_txt = mas_affpopup.fmt(affpopup_given)
        $ affpopup_now = int(_mas_getAffection())

        if affpopup_given > 0.0:
            m 3hub "Great! I added [affpopup_given_txt] affection, {w=0.5} just like you asked! {w=1} {i}(Your affection with [m_name] is [affpopup_now]!){/i}"
        else:
            m 3ekc "Hmm... nothing changed this time. {i}(Your affection with [m_name] is [affpopup_now]!){/i}"

        $ del affpopup_given, affpopup_given_txt, affpopup_now

    $ del affpopup_text, affpopup_amount, affpopup_op
    return


label mas_affpopup_remove_menu:
    $ affpopup_has_many = len(mas_affpopup.session_adds) > 1
    $ affpopup_added_txt = mas_affpopup.fmt(mas_affpopup.total())
    $ affpopup_last_txt = mas_affpopup.fmt(mas_affpopup.last())

    m 3eua "Which one would you like?{nw}"
    $ _history_list.pop()
    menu:
        m "Which one would you like?{fast}"

        "Remove the [affpopup_added_txt] affection I added this session":
            $ affpopup_taken = mas_affpopup.remove_all()
            $ affpopup_taken_txt = mas_affpopup.fmt(affpopup_taken)
            $ affpopup_now = int(_mas_getAffection())

            if affpopup_taken > 0.0:
                m 3ekc "Okay! {nw}"
                m 2eka "Just give me a second..."
                m 2dsc "...{w=1}"
                m 4hub "There! Removed [affpopup_taken_txt] affection. {i}(Your affection with [m_name] is [affpopup_now]!){/i}"
            else:
                m 3ekc "Hmm... I couldn't remove anything this time. {i}(Your affection with [m_name] is [affpopup_now]!){/i}"

            $ del affpopup_taken, affpopup_taken_txt, affpopup_now

        "Remove the [affpopup_last_txt] affection I added most recently" if affpopup_has_many:
            $ affpopup_taken = mas_affpopup.remove_last()
            $ affpopup_taken_txt = mas_affpopup.fmt(affpopup_taken)
            $ affpopup_now = int(_mas_getAffection())

            if affpopup_taken > 0.0:
                m 4eka "Oh, okay! Removed [affpopup_taken_txt] affection. {i}(Your affection with [m_name] is [affpopup_now]!){/i}"
            else:
                m 3ekc "Hmm... I couldn't remove anything this time. {i}(Your affection with [m_name] is [affpopup_now]!){/i}"

            $ del affpopup_taken, affpopup_taken_txt, affpopup_now

        "Back":
            pass

    $ del affpopup_has_many, affpopup_added_txt, affpopup_last_txt
    return

label mas_affpopup_ask:
    $ affpopup_has_added = mas_affpopup.total() > 0.0

    m 3eua "What will you do, I wonder...{nw}"
    $ _history_list.pop()
    menu:
        m "What will you do, I wonder...{fast}"

        "Add affection":
            call mas_affpopup_add

        "Remove..." if affpopup_has_added:
            call mas_affpopup_remove_menu

        "Close":
            pass

    $ del affpopup_has_added
    return

# All dialogue ends here!

init 10 python:
    if "mas_affpopup_extras" not in config.overlay_screens:
        config.overlay_screens.append("mas_affpopup_extras")

screen mas_affpopup_extras():
    zorder 53

    if store.mas_extramenu.menu_visible:
        frame:
            area (285, 450, 214, 177)
            style "mas_extra_menu_frame"
            has vbox
            spacing 2

            label "Manage Affection":
                text_style "mas_extra_menu_label_text"
                xalign 0.5

            textbutton _("Add affection"):
                style "mas_adjustable_button"
                selected False
                xsize 196
                ysize 35
                xalign 0.5
                action Jump("mas_affpopup_extras_add")

            textbutton _("Remove..."):
                style "mas_adjustable_button"
                selected False
                xsize 196
                ysize 35
                xalign 0.5
                sensitive store.mas_affpopup.total() > 0.0
                action Jump("mas_affpopup_extras_remove")

            textbutton _("Check affection"):
                style "mas_adjustable_button"
                selected False
                xsize 196
                ysize 35
                xalign 0.5
                action Jump("mas_affpopup_extras_checkaff")

label mas_affpopup_extras_add:
    $ store.mas_extramenu.menu_visible = False
    hide screen mas_extramenu_area
    call mas_affpopup_add
    jump mas_affpopup_extras_back

label mas_affpopup_extras_remove:
    $ store.mas_extramenu.menu_visible = False
    hide screen mas_extramenu_area
    call mas_affpopup_remove_menu
    jump mas_affpopup_extras_back

label mas_affpopup_extras_checkaff:
    $ store.mas_extramenu.menu_visible = False
    hide screen mas_extramenu_area
    call mas_affpopup_checkaff_flow
    jump mas_affpopup_extras_back

label mas_affpopup_checkaff_flow:
    $ affpopup_now = int(_mas_getAffection())
    m 5tsu "Feeling like checking affection hmm~?"
    show monika 2hua at t11 with dissolve_monika
    m 2hua "You currently have [affpopup_now] affection!"
    $ del affpopup_now
    return

label mas_affpopup_extras_back:
    show monika 1eua at t11 with dissolve_monika
    $ store.mas_extramenu.menu_visible = True
    show screen mas_extramenu_area
    jump mas_idle_loop


init 5 python:
    if store.mas_affpopup.SHOW_IN_TALK_MENU:
        addEvent(
            Event(
                persistent.event_database,
                eventlabel="mas_affpopup_button",
                prompt="Manage affection",
                category=["misc"],
                pool=True,
                unlocked=True
            ),
            restartBlacklist=True
        )
    else:
        persistent.event_database.pop("mas_affpopup_button", None)

label mas_affpopup_button:
    call mas_affpopup_ask

    # keep the button available after it's been used ;>
    python:
        try:
            _affpopup_ev = mas_getEV("mas_affpopup_button")
            if _affpopup_ev is not None:
                _affpopup_ev.unlocked = True
        except Exception:
            pass
    return

# End of THE WORLD

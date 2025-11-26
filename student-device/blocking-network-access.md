1. Block access to settings:
    ```bash
    sudo setfacl -m g:student:- -R /usr/bin/gnome-control-center
    ```
2. Add `disable-network.rules` to `/etc/polkit-1/rules.d/`:
    ```bash
    polkit.addRule(function(action, subject) {
        if (subject.user == "student" &&
            (action.id == "org.freedesktop.NetworkManager.enable-disable-network" ||
            action.id == "org.freedesktop.NetworkManager.enable-disable-wifi" ||
            action.id == "org.freedesktop.NetworkManager.enable-disable-wwan" ||
            action.id == "org.freedesktop.NetworkManager.network-control" ||
            action.id == "org.freedesktop.NetworkManager.settings.modify.system" ||
            action.id == "org.freedesktop.NetworkManager.settings.modify.global-dns" ||
            action.id == "org.freedesktop.NetworkManager.settings.modify.hostname")) {
            return polkit.Result.NO;
        }
    });
    ```
3. Restart the polkit service:
    ```bash
    sudo systemctl restart polkit
    ```
4. Confirm the rules are applied:
    ```bash
    nmcli radio wifi off
    ```
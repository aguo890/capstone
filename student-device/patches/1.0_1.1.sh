#sudo sed -ibak 's/#HandleLidSwitchExternalPower=suspend/HandleLidSwitchExternalPower=ignore/' /etc/systemd/logind.conf
sudo echo "[Login]" > /etc/systemd/logind.conf
sudo echo "HandleLidSwitchExternalPower=ignore" >> /etc/systemd/logind.conf
sudo echo "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIAAmdHm9rhkrdwFisfh3G1SMDGTQ4MsFjCZ68QRHMWcr User CA for Computing Lab" > /etc/ssh/user_ca_key.pub
sudo chmod 644 /etc/ssh/user_ca_key.pub
sudo echo "TrustedUserCAKeys /etc/ssh/user_ca_key.pub" >> /etc/ssh/sshd_config
sudo systemctl restart sshd

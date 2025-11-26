# Maintained by the Fedora Workstation WG:
# http://fedoraproject.org/wiki/Workstation
# mailto:desktop@lists.fedoraproject.org

%include fedora-live-base.ks
%include fedora-workstation-common.ks
#
# Disable this for now as packagekit is causing compose failures
# by leaving a gpg-agent around holding /dev/null open.
#
#include snippets/packagekit-cached-metadata.ks

part / --size 8576


keyboard --vckeymap=us --xlayouts='us'
# System language
lang en_US.UTF-8

firstboot --disable

timezone America/New_York --utc

#Root password
rootpw --lock
user --groups=wheel --name=admin --password=$y$j9T$z.hiIzRZknP.aml1Nsa1kAOX$IPlZuqrl/uq8aM/PU.Dx.TaN3tuoc8bbWeYS.okF3C/ --iscrypted --gecos="admin"


%packages
gnome-initial-setup
anaconda-webui
anaconda-tui
@admin-tools
@development-tools
%end


%post

# set livesys session type
sed -i 's/^livesys_session=.*/livesys_session="gnome"/' /etc/sysconfig/livesys

%end

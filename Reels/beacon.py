"""Optional BlueZ broadcast. Only a private IPv4 endpoint, never the pairing key."""
import socket
import sys
import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

AD = 'org.bluez.LEAdvertisement1'
MANAGER = 'org.bluez.LEAdvertisingManager1'
PATH = '/org/reeldirector/advertisement'


class Beacon(dbus.service.Object):
    @dbus.service.method('org.freedesktop.DBus.Properties',in_signature='s',out_signature='a{sv}')
    def GetAll(self,interface):
        if interface != AD:
            raise dbus.exceptions.DBusException('Unknown interface')
        return {'Type':dbus.String('broadcast'),
                'ServiceData':dbus.Dictionary({uuid:dbus.Array(payload,signature='y')},signature='sv')}

    @dbus.service.method(AD,in_signature='',out_signature='')
    def Release(self):
        loop.quit()


if __name__=='__main__':
    address,port,direction = sys.argv[1:]
    uuid = '701507c3-a9f0-4a41-913a-840825cb430'+direction
    payload = socket.inet_aton(address)+int(port).to_bytes(2,'big')
    DBusGMainLoop(set_as_default=True)
    bus = dbus.SystemBus()
    loop = GLib.MainLoop()
    objects = dbus.Interface(bus.get_object('org.bluez','/'),'org.freedesktop.DBus.ObjectManager')
    adapter = next(path for path,interfaces in objects.GetManagedObjects().items() if MANAGER in interfaces)
    manager = dbus.Interface(bus.get_object('org.bluez',adapter),MANAGER)
    beacon = Beacon(bus,PATH)
    manager.RegisterAdvertisement(dbus.ObjectPath(PATH),dbus.Dictionary({},signature='sv'),
        reply_handler=lambda: print('Bluetooth discovery active'),
        error_handler=lambda error: (print('Bluetooth unavailable',error),loop.quit()))
    loop.run()

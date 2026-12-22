#include "noah_hardware/socketcan_bus.hpp"

#include <cstring>

#if defined(__linux__)
#include <fcntl.h>
#include <linux/can.h>
#include <linux/can/raw.h>
#include <net/if.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>
#endif

namespace noah_hardware {

SocketCanBus::~SocketCanBus() {
    close();
}

bool SocketCanBus::open(const std::string& iface_name) {
#if defined(__linux__)
    close();
    fd_ = ::socket(PF_CAN, SOCK_RAW, CAN_RAW);
    if (fd_ < 0) {
        return false;
    }

    int recv_own = 0;
    ::setsockopt(fd_, SOL_CAN_RAW, CAN_RAW_RECV_OWN_MSGS, &recv_own, sizeof(recv_own));

    int rcvbuf_bytes = 1024 * 1024;
    ::setsockopt(fd_, SOL_SOCKET, SO_RCVBUF, &rcvbuf_bytes, sizeof(rcvbuf_bytes));

    struct ifreq ifr {};
    std::strncpy(ifr.ifr_name, iface_name.c_str(), IFNAMSIZ - 1);
    if (::ioctl(fd_, SIOCGIFINDEX, &ifr) < 0) {
        close();
        return false;
    }

    struct sockaddr_can addr {};
    addr.can_family = AF_CAN;
    addr.can_ifindex = ifr.ifr_ifindex;
    if (::bind(fd_, reinterpret_cast<struct sockaddr*>(&addr), sizeof(addr)) < 0) {
        close();
        return false;
    }

    const int flags = ::fcntl(fd_, F_GETFL, 0);
    if (flags >= 0) {
        ::fcntl(fd_, F_SETFL, flags | O_NONBLOCK);
    }
    return true;
#else
    (void)iface_name;
    return false;
#endif
}

void SocketCanBus::close() {
#if defined(__linux__)
    if (fd_ >= 0) {
        ::close(fd_);
        fd_ = -1;
    }
#endif
}

bool SocketCanBus::send_frame(const CanFrame& frame) {
#if defined(__linux__)
    if (fd_ < 0) {
        return false;
    }
    struct can_frame cf {};
    cf.can_id = frame.id & CAN_SFF_MASK;
    cf.can_dlc = frame.dlc;
    std::memcpy(cf.data, frame.data.data(), 8);
    return ::write(fd_, &cf, sizeof(cf)) == static_cast<ssize_t>(sizeof(cf));
#else
    (void)frame;
    return false;
#endif
}

bool SocketCanBus::recv_frame(CanFrame& out) {
#if defined(__linux__)
    if (fd_ < 0) {
        return false;
    }
    struct can_frame cf {};
    const ssize_t n = ::read(fd_, &cf, sizeof(cf));
    if (n != static_cast<ssize_t>(sizeof(cf))) {
        return false;
    }
    out.id = cf.can_id & CAN_SFF_MASK;
    out.dlc = cf.can_dlc;
    std::memcpy(out.data.data(), cf.data, 8);
    return true;
#else
    (void)out;
    return false;
#endif
}

}  // namespace noah_hardware
